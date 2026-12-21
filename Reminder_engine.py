import re
import threading
from datetime import datetime, timedelta
from typing import Callable, Optional

from Reminder_parser import (
    ADAPTER_DIR,
    BackgroundReminderClassifier,
    ReminderParseResult,
)
from Time_utils import add_one_month, get_current_date, get_now, get_temporal_context

# Thread-safe in-memory store (or hook for teammate's DB model)
try:
    ReminderMemory  # type: ignore[name-defined]
except NameError:
    class _InMemoryStore:
        def __init__(self):
            self._lock = threading.RLock()
            self._records: list[dict] = []
            self._lists: dict[str, list[str]] = {}
            self._next_id: int = 1

        def create(self, **kwargs) -> dict:
            with self._lock:
                record = {
                    "id": self._next_id,
                    "title": kwargs.get("title", "Untitled Reminder"),
                    "date": kwargs.get("date", get_current_date()),
                    "time": kwargs.get("time"),
                    "repeat": bool(kwargs.get("repeat", False)),
                    "repeat_frequency": kwargs.get("repeat_frequency", "none"),
                    "status": kwargs.get("status", "pending"),
                }
                self._next_id += 1
                self._records.append(record)
                print(f"AURA: Reminder saved -> #{record['id']} '{record['title']}' on {record['date']} at {record['time']}")
                return record

        def all(self) -> list[dict]:
            with self._lock:
                return list(self._records)

        def pending(self) -> list[dict]:
            with self._lock:
                return [r for r in self._records if r.get("status") == "pending"]

        def mark_done(self, reminder_id: int) -> dict | None:
            with self._lock:
                for rec in self._records:
                    if rec.get("id") == reminder_id:
                        rec["status"] = "completed"
                        return rec
                return None

        def delete(self, reminder_id: int) -> bool:
            with self._lock:
                before = len(self._records)
                self._records = [r for r in self._records if r.get("id") != reminder_id]
                return len(self._records) < before

        def save_list(self, name: str, items: list[str]):
            with self._lock:
                self._lists[name.lower()] = list(items)

        def get_list(self, name: str) -> list[str] | None:
            with self._lock:
                return self._lists.get(name.lower())

        def all_lists(self) -> dict[str, list[str]]:
            with self._lock:
                return dict(self._lists)

    class ReminderMemory:  # type: ignore[no-redef]
        objects = _InMemoryStore()


_SHARED_CLASSIFIER: BackgroundReminderClassifier | None = None


def get_shared_classifier(
    adapter_dir: str = ADAPTER_DIR,
    load_in_4bit: bool = True,
) -> BackgroundReminderClassifier:
    global _SHARED_CLASSIFIER
    if _SHARED_CLASSIFIER is None:
        _SHARED_CLASSIFIER = BackgroundReminderClassifier(
            adapter_dir=adapter_dir,
            load_in_4bit=load_in_4bit,
        )
    return _SHARED_CLASSIFIER


def resolve_anytime(now: datetime) -> tuple[str, str]:
    """Returns (YYYY-MM-DD, clock_time_str) for 'anytime' requests."""
    if now.hour < 12:
        return now.strftime("%Y-%m-%d"), "2:00 PM"
    elif 12 <= now.hour < 17:
        return now.strftime("%Y-%m-%d"), "6:00 PM"
    else:
        tomorrow = now + timedelta(days=1)
        return tomorrow.strftime("%Y-%m-%d"), "9:00 AM"


def extract_recurrence(text: str) -> tuple[bool, str]:
    text_lower = text.lower()

    daily_triggers = ["everyday", "every day", "daily", "each day", "for the next", "for 5 days", "for a week", "for one week", "for two weeks"]
    weekly_triggers = [
        "weekly", "every week", "every monday", "every tuesday",
        "every wednesday", "every thursday", "every friday",
        "every saturday", "every sunday",
    ]
    monthly_triggers = ["monthly", "every month"]

    if any(trigger in text_lower for trigger in daily_triggers):
        return True, "daily"
    elif any(trigger in text_lower for trigger in weekly_triggers):
        return True, "weekly"
    elif any(trigger in text_lower for trigger in monthly_triggers):
        return True, "monthly"

    return False, "none"


def compute_next_date(current_date_str: str, frequency: str) -> str:
    try:
        base_dt = datetime.strptime(current_date_str, "%Y-%m-%d")
    except (ValueError, TypeError):
        base_dt = get_now()

    freq = (frequency or "none").lower()
    if freq == "daily":
        return (base_dt + timedelta(days=1)).strftime("%Y-%m-%d")
    if freq == "weekly":
        return (base_dt + timedelta(weeks=1)).strftime("%Y-%m-%d")
    if freq == "monthly":
        return add_one_month(base_dt).strftime("%Y-%m-%d")
    return current_date_str


def _parse_clock_to_hm(time_str: str | None) -> tuple[int, int] | None:
    if not time_str:
        return None
    cleaned = time_str.strip().lower()
    match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", cleaned)
    if not match:
        return None

    hour = int(match.group(1))
    minute = int(match.group(2) or "0")
    meridiem = match.group(3)

    if meridiem == "pm" and hour != 12:
        hour += 12
    elif meridiem == "am" and hour == 12:
        hour = 0

    if 0 <= hour <= 23 and 0 <= minute <= 59:
        return hour, minute
    return None


def _resolve_deadline_date_and_time(deadline: str | None, now: datetime) -> tuple[str, str | None]:
    """
    Converts natural language deadlines like 'tomorrow at 5 PM' or 'friday evening'
    into an exact ('YYYY-MM-DD', '5:00 PM') pair so due-checks trigger accurately.
    """
    if not deadline:
        return now.strftime("%Y-%m-%d"), None

    d_lower = deadline.lower()
    target_dt = now

    if "day after tomorrow" in d_lower:
        target_dt = now + timedelta(days=2)
    elif "tomorrow" in d_lower:
        target_dt = now + timedelta(days=1)
    elif "next week" in d_lower:
        target_dt = now + timedelta(weeks=1)
    elif "next month" in d_lower:
        target_dt = add_one_month(now)
    else:
        weekdays = {
            "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
            "friday": 4, "saturday": 5, "sunday": 6,
        }
        for day_name, day_idx in weekdays.items():
            if day_name in d_lower:
                days_ahead = (day_idx - now.weekday()) % 7
                if days_ahead == 0:
                    days_ahead = 7
                target_dt = now + timedelta(days=days_ahead)
                break

    if "anytime" in d_lower:
        return resolve_anytime(target_dt)

    # Extract explicit clock time like "5 PM", "3:30pm", "17:00"
    time_match = re.search(r"\b(\d{1,2}(?::\d{2})?\s*(?:am|pm))\b", d_lower)
    if time_match:
        clock_str = time_match.group(1).upper()
    elif "morning" in d_lower:
        clock_str = "9:00 AM"
    elif "afternoon" in d_lower:
        clock_str = "2:00 PM"
    elif "evening" in d_lower:
        clock_str = "6:00 PM"
    elif "night" in d_lower or "tonight" in d_lower:
        clock_str = "8:30 PM"
    else:
        clock_str = None

    return target_dt.strftime("%Y-%m-%d"), clock_str


def _get_pending_records() -> list[dict]:
    if hasattr(ReminderMemory.objects, "pending"):
        return list(ReminderMemory.objects.pending())
    if hasattr(ReminderMemory.objects, "all"):
        return [r for r in ReminderMemory.objects.all() if r.get("status") == "pending"]
    return []


def list_reminders(show_all: bool = False) -> list[dict]:
    if show_all and hasattr(ReminderMemory.objects, "all"):
        records = list(ReminderMemory.objects.all())
    else:
        records = _get_pending_records()

    if not records:
        print("AURA: You have no pending reminders right now.")
        return []

    print("\nAURA: Here are your reminders:")
    for r in records:
        rid = r.get("id", "?")
        title = r.get("title", "Untitled Reminder")
        date = r.get("date", "")
        rtime = r.get("time") or "anytime"
        freq = r.get("repeat_frequency", "none")
        repeat_tag = f" [repeats {freq}]" if r.get("repeat") else ""
        status = r.get("status", "pending")
        print(f"  #{rid}: {title} — {date} at {rtime}{repeat_tag} ({status})")
    print()
    return records


def _extract_id_from_text(text: str) -> int | None:
    match = re.search(r"\b(\d+)\b", text)
    return int(match.group(1)) if match else None


def complete_reminder(command_text: str = "") -> bool:
    pending = _get_pending_records()
    if not pending:
        print("AURA: You don't have any pending reminders to complete.")
        return False

    target_id = _extract_id_from_text(command_text)
    if target_id is None:
        list_reminders(show_all=False)
        raw = input("Which reminder number did you finish? (or press Enter to cancel): ").strip()
        target_id = _extract_id_from_text(raw)
        if target_id is None:
            return False

    if hasattr(ReminderMemory.objects, "mark_done"):
        updated = ReminderMemory.objects.mark_done(target_id)
        if updated:
            print(f"AURA: Marked reminder #{target_id} ('{updated.get('title')}') as done!")
            return True

    print(f"AURA: Couldn't find pending reminder #{target_id}.")
    return False


def cancel_reminder(command_text: str = "") -> bool:
    pending = _get_pending_records()
    if not pending:
        print("AURA: You don't have any pending reminders to cancel.")
        return False

    target_id = _extract_id_from_text(command_text)
    if target_id is None:
        list_reminders(show_all=False)
        raw = input("Which reminder number should I cancel? (or press Enter to skip): ").strip()
        target_id = _extract_id_from_text(raw)
        if target_id is None:
            return False

    if hasattr(ReminderMemory.objects, "delete"):
        if ReminderMemory.objects.delete(target_id):
            print(f"AURA: Cancelled reminder #{target_id}.")
            return True

    print(f"AURA: Couldn't find reminder #{target_id}.")
    return False


def create_list(list_name: str = "shopping"):
    items = []
    print(f"AURA: Let's create your {list_name} list.")
    first_item = input("What would you like to add first? (or type 'cancel'): ").strip()

    if first_item.lower() not in {"cancel", "no", "nothing", ""}:
        items.append(first_item)

    while True:
        text = input("Would you like to add anything else to the list? (type the item, or 'no' to finish): ").strip()
        if text.lower() in {"no", "nothing", "done", "stop", "n"}:
            print("AURA: OK, list saved!")
            break
        elif text:
            items.append(text)
            print(f"Added '{text}'. Current items: {items}")

    if hasattr(ReminderMemory.objects, "save_list"):
        ReminderMemory.objects.save_list(list_name, items)

    print("Final List:", items)
    return items


def view_lists(list_name: str | None = None):
    if hasattr(ReminderMemory.objects, "get_list") and list_name:
        items = ReminderMemory.objects.get_list(list_name)
        if not items:
            print(f"AURA: No items found in '{list_name}' list.")
            return []
        print(f"AURA: {list_name.title()} list -> {items}")
        return items

    if hasattr(ReminderMemory.objects, "all_lists"):
        all_l = ReminderMemory.objects.all_lists()
        if not all_l:
            print("AURA: You don't have any saved lists yet.")
            return {}
        for name, items in all_l.items():
            print(f"  - {name.title()}: {items}")
        return all_l

    return None


def check_due_reminders(
    now: datetime | None = None,
    on_alert: Callable[[dict], None] | None = None,
) -> list[dict]:
    current_dt = now or get_now()
    today_str = current_dt.strftime("%Y-%m-%d")
    triggered = []

    for rec in _get_pending_records():
        if rec.get("date") != today_str:
            continue

        hm = _parse_clock_to_hm(rec.get("time"))
        if hm is None:
            continue

        target_hour, target_minute = hm
        if (current_dt.hour, current_dt.minute) >= (target_hour, target_minute):
            triggered.append(rec)
            msg = f"\n🔔 AURA Reminder: {rec.get('title', 'Untitled Reminder')} ({rec.get('time')})\n"
            if on_alert:
                on_alert(rec)
            else:
                print(msg)

            if rec.get("repeat") and rec.get("repeat_frequency") in ("daily", "weekly", "monthly"):
                rec["date"] = compute_next_date(today_str, rec["repeat_frequency"])
                rec["status"] = "pending"
            else:
                rec["status"] = "triggered"

    return triggered


def start_reminder_watcher(
    poll_seconds: int = 30,
    on_alert: Callable[[dict], None] | None = None,
) -> tuple[threading.Event, threading.Thread]:
    stop_event = threading.Event()

    def _loop():
        while not stop_event.is_set():
            check_due_reminders(now=get_now(), on_alert=on_alert)
            stop_event.wait(poll_seconds)

    thread = threading.Thread(target=_loop, name="aura-reminder-watcher", daemon=True)
    thread.start()
    return stop_event, thread


def save_parsed_reminder(
    raw_text: str,
    parsed_result: ReminderParseResult,
    current_time: datetime | None = None,
) -> dict | None:
    """
    Takes a confirmed ReminderParseResult from the background classifier, resolves
    dates/times/recurrence, asks for a clock time only if missing, and saves it.
    """
    now = current_time or get_now()
    _ = get_temporal_context(now)

    task_title = parsed_result.task
    if not task_title:
        return None

    date_str, clock_time = _resolve_deadline_date_and_time(parsed_result.deadline, now)
    is_repeat, repeat_freq = extract_recurrence(raw_text)

    if not clock_time:
        if "anytime" in raw_text.lower():
            date_str, suggested_time = resolve_anytime(now)
            confirm = input(
                f"AURA: Since anytime works, how about {suggested_time} on {date_str}? "
                "(Press Enter to accept, or type a time): "
            ).strip()
            clock_time = confirm if confirm else suggested_time
        else:
            user_time = input(f"AURA: At what time on {date_str} should I remind you about '{task_title}'? ").strip()
            if "anytime" in user_time.lower():
                date_str, suggested_time = resolve_anytime(now)
                clock_time = suggested_time
            elif user_time == "":
                clock_time = "9:00 AM"
            else:
                clock_time = user_time

    return ReminderMemory.objects.create(
        title=task_title,
        date=date_str,
        time=clock_time,
        repeat=is_repeat,
        repeat_frequency=repeat_freq,
        status="pending",
    )


def handle_reminder_or_list_command(
    user_text: str,
    classifier: Optional[BackgroundReminderClassifier] = None,
    current_time: datetime | None = None,
) -> tuple[bool, object]:
    """
    Checks if `user_text` is a reminder/list command or classified as a reminder
    by the background Llama classifier.
    Returns (handled: bool, result: Any).
    """
    now = current_time or get_now()
    text_lower = (user_text or "").strip().lower()
    if not text_lower:
        return False, None

    # 1. Explicit list & reminder management commands
    if any(k in text_lower for k in ["show reminders", "my reminders", "list reminders", "view reminders", "upcoming reminders"]):
        return True, list_reminders(show_all="all" in text_lower)

    if any(k in text_lower for k in ["mark done", "completed reminder", "finish reminder", "done with reminder"]):
        return True, complete_reminder(text_lower)

    if any(k in text_lower for k in ["cancel reminder", "delete reminder", "remove reminder"]):
        return True, cancel_reminder(text_lower)

    if any(k in text_lower for k in ["show list", "view list", "my list", "shopping list items"]):
        return True, view_lists("shopping")

    if any(k in text_lower for k in ["create a list", "make a list", "shopping list", "new list"]):
        return True, create_list("shopping")

    # 2. Classify prompt via the background Llama 3.2 1B reminder classifier
    active_classifier = classifier or get_shared_classifier()
    parsed: ReminderParseResult = active_classifier.classify_sync(user_text)

    if parsed.is_reminder:
        saved = save_parsed_reminder(user_text, parsed, current_time=now)
        return True, saved

    # Not a reminder -> let Qwen handle normal conversation
    return False, None

# ===========================================================================
# OOP WRAPPERS FOR AURA CONVERSATION ENGINE INTEGRATION
# ===========================================================================
from dataclasses import dataclass

DEFAULT_ALARM_SOUND = None

@dataclass
class Reminder:
    id: int
    task: str
    scheduled_time: str
    recurrence: Optional[str] = None
    status: str = "pending"


class ReminderEngine:
    def __init__(self, db_path: str = "aura_reminders.db"):
        self.db_path = db_path
        self.memory = ReminderMemory.objects

    def get_upcoming_reminders(self) -> list[Reminder]:
        records = self.memory.pending()
        reminders = []
        for r in records:
            reminders.append(
                Reminder(
                    id=r.get("id", 0),
                    task=r.get("title", "Untitled Reminder"),
                    scheduled_time=f"{r.get('date', '')} {r.get('time', '')}".strip(),
                    recurrence=r.get("repeat_frequency") if r.get("repeat") else None,
                    status=r.get("status", "pending"),
                )
            )
        return reminders

    def cancel_reminder(self, rem_id: int) -> bool:
        return self.memory.delete(rem_id)

    def process_user_message(self, user_text: str):
        try:
            classifier = get_shared_classifier()
            return classifier.classify_sync(user_text)
        except Exception:
            return BackgroundReminderClassifier._fallback_heuristic_parse(user_text)

    def save_reminder(self, parsed_result) -> Reminder:
        saved_dict = save_parsed_reminder(parsed_result.task or "", parsed_result)
        if saved_dict:
            return Reminder(
                id=saved_dict.get("id", 0),
                task=saved_dict.get("title", ""),
                scheduled_time=f"{saved_dict.get('date', '')} {saved_dict.get('time', '')}".strip(),
                recurrence=saved_dict.get("repeat_frequency") if saved_dict.get("repeat") else None,
                status=saved_dict.get("status", "pending"),
            )
        return Reminder(id=0, task=parsed_result.task or "", scheduled_time="soon")


class ReminderScheduler:
    def __init__(
        self,
        engine: ReminderEngine,
        on_trigger: Callable[[Reminder], None],
        sound_path: Optional[str] = None,
    ):
        self.engine = engine
        self.on_trigger = on_trigger
        self.sound_path = sound_path
        self._stop_event: Optional[threading.Event] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        def _alert(rec):
            rem = Reminder(
                id=rec.get("id", 0),
                task=rec.get("title", ""),
                scheduled_time=f"{rec.get('date', '')} {rec.get('time', '')}".strip(),
                recurrence=rec.get("repeat_frequency") if rec.get("repeat") else None,
                status=rec.get("status", "triggered"),
            )
            self.on_trigger(rem)

        self._stop_event, self._thread = start_reminder_watcher(
            poll_seconds=10, on_alert=_alert
        )

    def stop(self):
        if self._stop_event:
            self._stop_event.set()
