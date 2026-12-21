import json
import os
import queue
import re
import threading
from pathlib import Path
from typing import Callable, Optional

from pydantic import BaseModel, Field
try:
    import torch
    from unsloth import FastLanguageModel
    HAS_UNSLOTH = True
except ImportError:
    torch = None
    FastLanguageModel = None
    HAS_UNSLOTH = False

BASE_DIR = Path(__file__).resolve().parent
ADAPTER_DIR = os.getenv(
    "AURA_REMINDER_ADAPTER", str(BASE_DIR / "llama32_1b_reminder_lora")
)
MAX_SEQ_LENGTH = 512

SYSTEM_PROMPT = """You are a reminder classifier and parser.
Given a user prompt:
1. Determine if the prompt is asking to set, schedule, or keep track of a reminder/task.
2. If it IS a reminder:
  - Set "is_reminder" to true.
  - Set "task" to the core action or item to remember (concise, natural phrasing).
  - Set "deadline" to the combined date/day/relative time and clock time (e.g., "tomorrow at 5 PM", "friday evening", "3:30pm", or null if no deadline is mentioned).
3. If it is NOT a reminder (e.g., a question, greeting, opinion, or general statement):
  - Set "is_reminder" to false, "task" to null, and "deadline" to null.

Return ONLY valid JSON with keys: "is_reminder", "task", "deadline"."""


class ReminderParseResult(BaseModel):
    is_reminder: bool
    task: Optional[str] = Field(default=None)
    deadline: Optional[str] = Field(default=None)

    def model_post_init(self, __context) -> None:
        if not self.is_reminder:
            self.task = None
            self.deadline = None
        else:
            if self.task is not None:
                self.task = self.task.strip() or None
            if self.deadline is not None:
                self.deadline = self.deadline.strip() or None
            if not self.task:
                self.is_reminder = False
                self.deadline = None


class ReminderExtractor:
    DURATION_PATTERN = re.compile(
        r"\b(for\s+(?:the\s+next\s+)?(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:day|days|week|weeks|month|months))\b",
        flags=re.IGNORECASE,
    )
    TIME_PATTERN = re.compile(
        r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b",
        flags=re.IGNORECASE,
    )

    def __init__(self, adapter_dir: str = ADAPTER_DIR, load_in_4bit: bool = True):
        if not HAS_UNSLOTH:
            raise RuntimeError("PyTorch or Unsloth not installed in current environment.")
        if not os.path.exists(adapter_dir):
            raise FileNotFoundError(
                f"LoRA adapter directory not found at '{adapter_dir}'. "
                "Place 'llama32_1b_reminder_lora' in the 'Reminder system' folder or set AURA_REMINDER_ADAPTER."
            )
        self._infer_lock = threading.Lock()
        self.model, self.tokenizer = FastLanguageModel.from_pretrained(
            model_name=adapter_dir,
            max_seq_length=MAX_SEQ_LENGTH,
            dtype=None,
            load_in_4bit=load_in_4bit,
        )
        FastLanguageModel.for_inference(self.model)

    @staticmethod
    def _extract_json_object(raw_text: str) -> dict:
        text = raw_text.strip()
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()

        try:
            parsed = json.loads(text)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            pass

        match = re.search(r"\{.*\}", text, flags=re.DOTALL)
        if match:
            try:
                parsed = json.loads(match.group(0))
                if isinstance(parsed, dict):
                    return parsed
            except json.JSONDecodeError:
                pass

        return {"is_reminder": False, "task": None, "deadline": None}

    def _apply_post_rules(self, prompt: str, parsed_dict: dict) -> dict:
        if not parsed_dict.get("is_reminder"):
            return parsed_dict

        prompt_lower = prompt.lower()
        deadline = parsed_dict.get("deadline")
        deadline_str = str(deadline).strip() if deadline else ""

        duration_match = self.DURATION_PATTERN.search(prompt)
        if duration_match:
            duration_phrase = duration_match.group(1).strip()
            time_match = self.TIME_PATTERN.search(prompt)
            clock_time = time_match.group(1).strip() if time_match else None

            if "tomorrow" not in prompt_lower and "tomorrow" in deadline_str.lower():
                deadline_str = re.sub(
                    r"\btomorrow\b",
                    duration_phrase,
                    deadline_str,
                    flags=re.IGNORECASE,
                )
            elif duration_phrase.lower() not in deadline_str.lower():
                if clock_time and clock_time.lower() not in deadline_str.lower():
                    deadline_str = f"{duration_phrase} at {clock_time}"
                else:
                    deadline_str = duration_phrase

        parsed_dict["deadline"] = deadline_str or None
        return parsed_dict

    def parse(self, user_prompt: str) -> ReminderParseResult:
        cleaned_prompt = (user_prompt or "").strip()
        if not cleaned_prompt:
            return ReminderParseResult(is_reminder=False)

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": cleaned_prompt},
        ]

        with self._infer_lock:
            inputs = self.tokenizer.apply_chat_template(
                messages,
                tokenize=True,
                add_generation_prompt=True,
                return_tensors="pt",
                return_dict=False,
            ).to(self.model.device)

            with torch.no_grad():
                outputs = self.model.generate(
                    input_ids=inputs,
                    max_new_tokens=128,
                    do_sample=False,
                    pad_token_id=self.tokenizer.eos_token_id,
                )

        prompt_len = inputs.shape[1]
        response_text = self.tokenizer.decode(
            outputs[0][prompt_len:],
            skip_special_tokens=True,
        )

        raw_dict = self._extract_json_object(response_text)

        if "is_reminder" not in raw_dict and "what" in raw_dict:
            when_part = str(raw_dict.get("when") or "").strip()
            time_part = str(raw_dict.get("time") or "").strip()
            combined_deadline = (
                f"{when_part} at {time_part}"
                if (when_part and time_part)
                else (when_part or time_part or None)
            )
            raw_dict = {
                "is_reminder": bool(raw_dict.get("what")),
                "task": raw_dict.get("what"),
                "deadline": combined_deadline,
            }

        raw_dict = self._apply_post_rules(cleaned_prompt, raw_dict)

        try:
            return ReminderParseResult(**raw_dict)
        except Exception:
            return ReminderParseResult(is_reminder=False)


class BackgroundReminderClassifier:
    """
    Loads ReminderExtractor in a background daemon thread on startup and classifies
    prompts asynchronously via a worker queue without blocking AURA's main loop.
    """

    def __init__(
        self,
        adapter_dir: str = ADAPTER_DIR,
        load_in_4bit: bool = True,
        on_reminder_detected: Optional[Callable[[str, ReminderParseResult], None]] = None,
    ):
        self.adapter_dir = adapter_dir
        self.load_in_4bit = load_in_4bit
        self.on_reminder_detected = on_reminder_detected

        self.extractor: Optional[ReminderExtractor] = None
        self.load_error: Optional[Exception] = None
        self._ready_event = threading.Event()
        self._stop_event = threading.Event()
        self._queue: queue.Queue[tuple[str, Optional[Callable[[ReminderParseResult], None]]]] = queue.Queue()

        self._worker_thread = threading.Thread(
            target=self._worker_loop,
            name="aura-reminder-classifier",
            daemon=True,
        )
        self._worker_thread.start()

    @property
    def is_ready(self) -> bool:
        return self._ready_event.is_set() and self.extractor is not None

    def _worker_loop(self):
        try:
            self.extractor = ReminderExtractor(
                adapter_dir=self.adapter_dir,
                load_in_4bit=self.load_in_4bit,
            )
        except Exception as exc:
            self.load_error = exc
        finally:
            self._ready_event.set()

        while not self._stop_event.is_set():
            try:
                prompt, callback = self._queue.get(timeout=0.5)
            except queue.Empty:
                continue

            try:
                if self.extractor is not None:
                    result = self.extractor.parse(prompt)
                else:
                    result = self._fallback_heuristic_parse(prompt)

                if callback:
                    callback(result)
                if result.is_reminder and self.on_reminder_detected:
                    self.on_reminder_detected(prompt, result)
            finally:
                self._queue.task_done()

    @staticmethod
    def _fallback_heuristic_parse(prompt: str) -> ReminderParseResult:
        """Lightweight fallback if GPU/LoRA model isn't available on the current machine."""
        lower = prompt.lower()
        triggers = ("remind me to ", "set a reminder to ", "don't let me forget to ", "remember to ")
        for trig in triggers:
            if trig in lower:
                idx = lower.index(trig) + len(trig)
                task_part = prompt[idx:].strip()
                return ReminderParseResult(is_reminder=True, task=task_part, deadline=None)
        return ReminderParseResult(is_reminder=False)

    def classify_async(
        self,
        prompt: str,
        callback: Optional[Callable[[ReminderParseResult], None]] = None,
    ):
        """Non-blocking submission: classifies in the background and fires callback when done."""
        self._queue.put((prompt, callback))

    def classify_sync(self, prompt: str, timeout: float = 10.0) -> ReminderParseResult:
        """Submits to the background classifier thread and waits up to `timeout` seconds."""
        done = threading.Event()
        holder: list[ReminderParseResult] = []

        def _on_done(res: ReminderParseResult):
            holder.append(res)
            done.set()

        self.classify_async(prompt, callback=_on_done)
        if done.wait(timeout=timeout) and holder:
            return holder[0]
        return self._fallback_heuristic_parse(prompt)

    def stop(self):
        self._stop_event.set()


if __name__ == "__main__":
    classifier = BackgroundReminderClassifier()
    print("Loading classifier in background...")
    res = classifier.classify_sync("Remind me to take my medicine at 5pm tomorrow", timeout=60.0)
    print("Result:", res.model_dump())
    classifier.stop()