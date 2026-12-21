import json
import os
import random
import threading
import time
from typing import Callable, Optional

import ollama


DEFAULT_QUESTIONS = [
    {
        "question": "Would you rather explore a cozy floating library in the clouds or a quiet bioluminescent underwater garden?",
        "option_a": "Cozy floating cloud library",
        "option_b": "Quiet bioluminescent underwater garden",
    },
    {
        "question": "Would you rather have a bottomless cup of your favorite warm drink or a magic ticket to any concert or movie?",
        "option_a": "Bottomless favorite warm drink",
        "option_b": "Magic ticket to any show",
    },
    {
        "question": "Would you rather spend a slow rainy afternoon building a blanket fort or stargazing on a clear hilltop?",
        "option_a": "Cozy rainy-day blanket fort",
        "option_b": "Stargazing on a clear hilltop",
    },
]


class GameControlInterrupt(Exception):
    """Raised internally when user or robot stops/switches mid-turn."""

    def __init__(self, result: dict):
        super().__init__(result.get("action", "stop"))
        self.result = result


class RobotGameSession:
    """
    Wraps physical robot I/O (TTS, STT, expressions, idle timeout, hardware interrupts),
    stop/switch voice commands, and timed stress-level adaptation.
    """

    STOP_WORDS = {"stop", "quit", "exit", "back", "end game", "stop game", "cancel game"}
    SWITCH_PHRASES = (
        "switch game",
        "switch the game",
        "change game",
        "change the game",
        "another game",
        "different game",
        "new game",
        "play something else",
        "switch to ",
    )

    def __init__(
        self,
        game_name: str,
        stress_level: str = "high",
        get_current_stress_fn: Optional[Callable[[], str]] = None,
        speak_fn: Optional[Callable[[str], None]] = None,
        listen_fn: Optional[Callable[[], str]] = None,
        expression_fn: Optional[Callable[[str], None]] = None,
        hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
        adapt_interval_sec: float = 90.0,
        idle_timeout_sec: float = 45.0,
    ):
        self.game_name = game_name
        self.stress_level = (stress_level or "high").strip().lower()
        self.get_current_stress_fn = get_current_stress_fn
        self.speak_fn = speak_fn or print
        self.listen_fn = listen_fn or input
        self.expression_fn = expression_fn or (lambda expr: None)
        self.hardware_interrupt_fn = hardware_interrupt_fn
        self.adapt_interval_sec = adapt_interval_sec
        self.idle_timeout_sec = idle_timeout_sec

        self.start_time = time.monotonic()
        self.last_adapt_check = self.start_time
        self.difficulty_reduced = False
        self.robot_switch_offered = False

    def say(self, text: str, expression: Optional[str] = None):
        if expression:
            self.expression_fn(expression)
        self.speak_fn(text)

    def react(self, expression: str):
        self.expression_fn(expression)

    def _check_hardware_interrupt(self):
        if self.hardware_interrupt_fn:
            reason = self.hardware_interrupt_fn()
            if reason:
                self.say(
                    f"Pausing {self.game_name} for a moment ({reason}).",
                    expression="gentle_pulse",
                )
                raise GameControlInterrupt({"action": "stop", "reason": f"hardware:{reason}"})

    def _raw_listen(self, prompt: str = "") -> str:
        if prompt:
            self.say(prompt)

        if self.listen_fn is input:
            holder: list[str] = []
            done = threading.Event()

            def _read():
                try:
                    holder.append(input())
                except EOFError:
                    holder.append("stop")
                finally:
                    done.set()

            t = threading.Thread(target=_read, daemon=True)
            t.start()
            if not done.wait(timeout=self.idle_timeout_sec):
                self.say(
                    "Take your time—I'm right here whenever you're ready, or say 'stop' to take a break.",
                    expression="gentle_pulse",
                )
                done.wait()
            return holder[0] if holder else ""

        return self.listen_fn()

    def ask(self, prompt: str = "") -> str:
        """
        Reads user response while intercepting hardware interrupts, stop commands,
        and game-switch requests at any point in the game.
        """
        self._check_hardware_interrupt()
        raw = (self._raw_listen(prompt) or "").strip()
        lower = raw.lower()

        if lower in self.STOP_WORDS or any(lower == f"aura {w}" for w in self.STOP_WORDS):
            self.say(f"Stopping {self.game_name}. Let's take a breather!", expression="calm_nod")
            raise GameControlInterrupt({"action": "stop", "reason": "user_request"})

        for phrase in self.SWITCH_PHRASES:
            if phrase in lower:
                target = None
                if "switch to " in lower:
                    target = lower.split("switch to ", 1)[1].strip() or None
                elif "play " in lower and "something else" not in lower:
                    target = lower.split("play ", 1)[1].strip() or None
                self.say("Sure thing! Let's switch games.", expression="happy_nod")
                raise GameControlInterrupt(
                    {
                        "action": "switch",
                        "target_game": target,
                        "reason": "user_request",
                    }
                )

        return raw

    def check_stress_adaptation(self, on_reduce_difficulty: Optional[Callable[[], Optional[str]]] = None):
        """
        Periodically checks if stress has stayed high over `adapt_interval_sec`.
        1st trigger: reduces difficulty via callback and informs the user.
        2nd trigger: offers a robot-initiated game switch if stress still hasn't eased.
        """
        now = time.monotonic()
        if (now - self.last_adapt_check) < self.adapt_interval_sec:
            return
        self.last_adapt_check = now

        current_stress = (
            self.get_current_stress_fn().strip().lower()
            if self.get_current_stress_fn
            else self.stress_level
        )

        if current_stress not in {"high", "negative", "stressed"}:
            return

        if not self.difficulty_reduced:
            self.difficulty_reduced = True
            msg = None
            if on_reduce_difficulty:
                msg = on_reduce_difficulty()
            self.say(
                msg or "Let's make this a little lighter and easier so you can relax.",
                expression="gentle_pulse",
            )
            return

        if not self.robot_switch_offered:
            self.robot_switch_offered = True
            self.say(
                "You still seem a bit tense—would you like me to switch to an even calmer game for you?",
                expression="curious_tilt",
            )
            reply = self.ask().lower()
            if any(w in reply for w in ("yes", "yeah", "yep", "sure", "ok", "okay", "switch", "please")):
                raise GameControlInterrupt(
                    {
                        "action": "switch",
                        "target_game": None,
                        "reason": "robot_wish",
                    }
                )
            self.say("No problem at all, we'll keep going right here at your pace.", expression="calm_nod")


def would_you_rather(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Would You Rather",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    calm_tone = {"enabled": False}

    def _reduce_difficulty():
        calm_tone["enabled"] = True
        return "I'll keep things extra lighthearted and low-pressure—no overthinking required."

    # -----------------------------------
    # LOAD QUESTIONS
    # -----------------------------------

    def load_questions():
        base_dir = os.path.dirname(os.path.abspath(__file__))
        candidate_paths = [
            "would_you_rather.json",
            os.path.join(base_dir, "would_you_rather.json"),
        ]
        for path in candidate_paths:
            if os.path.exists(path):
                with open(path, "r", encoding="utf-8") as file:
                    return json.load(file)
        raise FileNotFoundError("would_you_rather.json")

    # -----------------------------------
    # ASK OLLAMA FOR AURA'S REACTION
    # -----------------------------------

    def aura_reaction(
        question,
        option_a,
        option_b,
        user_choice,
        aura_choice,
    ):
        user_option = option_a if user_choice == "A" else option_b
        aura_option = option_a if aura_choice == "A" else option_b

        tone_line = (
            "- Keep it extra soothing, warm, and low-pressure.\n"
            if calm_tone["enabled"]
            else ""
        )

        prompt = f"""
You are AURA, a friendly and playful stress-relief robot.

You are playing a Would You Rather game with the user.

Question:
{question}

Option A:
{option_a}

Option B:
{option_b}

The user chose:
{user_choice} - {user_option}

You chose:
{aura_choice} - {aura_option}

React naturally to the user's choice.

Rules:
- Be friendly and playful.
- If you chose the same option, say that you agree.
- If you chose differently, react playfully to the disagreement.
- Keep the response short, around 1 or 2 sentences.
- Do not explain the rules.
- Do not mention that you are an AI or language model.
{tone_line}"""

        try:
            response = ollama.chat(
                model="qwen3.8b",
                messages=[
                    {
                        "role": "user",
                        "content": prompt,
                    }
                ],
            )
            return response["message"]["content"]
        except Exception:
            if user_choice == aura_choice:
                return "Ooh, we totally think alike on that one! 😄"
            else:
                return "Haha, interesting choice! I went the other way around. 🤖"

    # -----------------------------------
    # GET USER CHOICE
    # -----------------------------------

    def get_user_choice():
        while True:
            choice = session.ask("\nYour choice (A/B): ").strip().upper()

            if choice in ["A", "B"]:
                return choice

            if choice == "Q":
                return "Q"

            session.say("Please enter A, B or Q.", expression="curious_tilt")

    def play_would_you_rather():
        try:
            questions = load_questions()
        except FileNotFoundError:
            session.say(
                "\n[Error]: 'would_you_rather.json' file not found. Using built-in starter questions.",
                expression="gentle_pulse",
            )
            questions = list(DEFAULT_QUESTIONS)

        remaining_questions = questions.copy()

        session.say("\n=================================")
        session.say("       WOULD YOU RATHER?")
        session.say("=================================")

        session.say("\nAURA: Let's play Would You Rather!", expression="happy_bounce")
        session.say("AURA: Choose A or B.")
        session.say("AURA: Enter Q whenever you want to stop.")

        while remaining_questions:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)

            question_data = random.choice(remaining_questions)
            remaining_questions.remove(question_data)

            question = question_data["question"]
            option_a = question_data["option_a"]
            option_b = question_data["option_b"]

            session.say("\n---------------------------------")
            session.say("WOULD YOU RATHER?")
            session.say("---------------------------------")

            session.say(question, expression="curious_tilt")

            session.say(f"\nA: {option_a}")
            session.say(f"B: {option_b}")

            user_choice = get_user_choice()

            if user_choice == "Q":
                break

            aura_choice = random.choice(["A", "B"])

            session.react("thinking_tilt")
            session.say("\nAURA is thinking...")
            session.say(f"AURA chose: {aura_choice}")

            session.say("\nAURA:")

            reaction = aura_reaction(
                question,
                option_a,
                option_b,
                user_choice,
                aura_choice,
            )

            session.say(reaction, expression="happy_nod")

            next_question = session.ask(
                "\nPress ENTER for the next question or Q to quit: "
            )

            if next_question.strip().upper() == "Q":
                break

        session.say("\n=================================")
        session.say("       GAME FINISHED")
        session.say("=================================")

        session.say("AURA: That was fun! 😄", expression="celebrate")

    try:
        play_would_you_rather()
        return {"action": "completed"}
    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    would_you_rather()