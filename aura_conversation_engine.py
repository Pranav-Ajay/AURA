

import random
import re
import sys
import uuid
from datetime import datetime, timezone as dt_timezone
from pathlib import Path
from typing import Callable, Optional

try:
    import ollama
except ImportError:
    ollama = None

# ---------------------------------------------------------------------------
# Path Setup (supports running from project_root/ or conversation/)
# ---------------------------------------------------------------------------
CONV_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CONV_DIR.parent
REMINDER_DIR = PROJECT_ROOT / "Reminder system"

# Support game_agents either at project_root/game_agents or conversation/game_agents
GAME_AGENTS_DIR = (
    PROJECT_ROOT / "game_agents"
    if (PROJECT_ROOT / "game_agents").exists()
    else CONV_DIR / "game_agents"
)

for _p in (CONV_DIR, REMINDER_DIR, GAME_AGENTS_DIR, PROJECT_ROOT):
    if _p.exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from onboarding import ProfileManager  # noqa: E402
from Reminder_engine import (  # noqa: E402
    DEFAULT_ALARM_SOUND,
    Reminder,
    ReminderEngine,
    ReminderScheduler,
)

# SQLite / Django CRUD layer
try:
    _db_root = PROJECT_ROOT if (PROJECT_ROOT / "aura_db").exists() else CONV_DIR
    if str(_db_root) not in sys.path:
        sys.path.insert(0, str(_db_root))
    from aura_db import crud as aura_db_crud
except Exception:
    aura_db_crud = None

# ---------------------------------------------------------------------------
# Import all 10 stress-relief game agents from `game_agents/`
# ---------------------------------------------------------------------------
def _missing_game_stub(name: str):
    def _stub(**kwargs) -> dict:
        speak = kwargs.get("speak_fn") or print
        speak(f"Sorry, the module for {name} isn't loaded yet.")
        return {"action": "stop", "reason": "module_missing"}
    return _stub


try:
    from game_agents.i_spy import i_spy
except ImportError:
    i_spy = _missing_game_stub("I Spy With My Little Eye")

try:
    from game_agents.would_you_rather import would_you_rather
except ImportError:
    would_you_rather = _missing_game_stub("Would You Rather")

try:
    from game_agents.story_game import story_game
except ImportError:
    story_game = _missing_game_stub("Story Builder")

try:
    from game_agents.alphabet_game import alphabet_game
except ImportError:
    alphabet_game = _missing_game_stub("The Alphabet Game")

try:
    from game_agents.name_place_animal_thing import name_place_animal_thing
except ImportError:
    name_place_animal_thing = _missing_game_stub("Name, Place, Animal, Thing")

try:
    from game_agents.word_chain import word_chain
except ImportError:
    word_chain = _missing_game_stub("Word Chain")

try:
    from game_agents.count_backwards import count_backwards
except ImportError:
    count_backwards = _missing_game_stub("Count Backwards")

try:
    from game_agents.higher_or_lower import higher_or_lower
except ImportError:
    higher_or_lower = _missing_game_stub("Higher or Lower")

try:
    from game_agents.number_detective import Number_detective
except ImportError:
    Number_detective = _missing_game_stub("The Number Detective Game")

try:
    from game_agents.memory_game import memory_game
except ImportError:
    memory_game = _missing_game_stub("The Memory Game")


# ---------------------------------------------------------------------------
# Game Registry & Metadata
# ---------------------------------------------------------------------------
GAME_INFO = {
    1: {
        "name": "I Spy With My Little Eye",
        "desc": "Look around the room and guess the object AURA spots using your camera.",
        "aliases": ["i spy", "spy", "camera game", "1"],
    },
    2: {
        "name": "Would You Rather",
        "desc": "Choose between two fun, lighthearted scenarios.",
        "aliases": ["would you rather", "rather", "wyr", "2"],
    },
                                                                                                                                                                                                                            3: {
                                                                                                                                                                                                                                "name": "Story Builder",
                                                                                                                                                                                                                                "desc": "Co-create a relaxing, imaginative story together sentence by sentence.",
                                                                                                                                                                                                                                "aliases": ["story", "story builder", "story telling", "storytelling", "3"],
                                                                                                                                                                                                                            },
    4: {
        "name": "The Alphabet Game",
        "desc": "Take turns naming items from A to Z in your favorite category.",
        "aliases": ["alphabet", "alphabet game", "a to z", "4"],
    },
    5: {
        "name": "Name, Place, Animal, Thing",
        "desc": "Pick a random letter and name a Name, Place, Animal, and Thing.",
        "aliases": ["name place animal thing", "name place", "npat", "5"],
    },
    6: {
        "name": "Word Chain",
        "desc": "Say a word starting with the last letter of the previous word.",
        "aliases": ["word chain", "chain", "word", "6"],
    },
    7: {
        "name": "Count Backwards",
        "desc": "A grounding rhythmic exercise counting down together step-by-step.",
        "aliases": ["count backwards", "count", "counting", "backwards", "7"],
    },
    8: {
        "name": "Higher or Lower",
        "desc": "Guess the secret number using higher or lower clues.",
        "aliases": ["higher or lower", "higher", "lower", "8"],
    },
    9: {
        "name": "The Number Detective Game",
        "desc": "Use clever math clues to uncover the hidden number.",
        "aliases": ["number detective", "detective", "number game", "9"],
    },
    10: {
        "name": "The Memory Game",
        "desc": "Remember a short sequence of words and numbers.",
        "aliases": ["memory", "memory game", "sequence", "10"],
    },
}

GAME_RUNNERS: dict[int, Callable[..., dict]] = {
    1: i_spy,
    2: would_you_rather,
    3: story_game,
    4: alphabet_game,
    5: name_place_animal_thing,
    6: word_chain,
    7: count_backwards,
    8: higher_or_lower,
    9: Number_detective,
    10: memory_game,
}


# ---------------------------------------------------------------------------
# Main Conversation & Orchestration Engine
# ---------------------------------------------------------------------------
class AuraConversationEngine:
    """
    AURA's unified runtime engine combining:
      1. Personalized Qwen3:8b conversation (grounded in onboarding profile)
      2. Continuous stress-aware support & 10-game stress-relief launcher
      3. Background reminder classification, SQLite storage, and alarm firing
    """

    GAME_TRIGGER_PHRASES = (
        "play a game",
        "play game",
        "let's play",
        "lets play",
        "want to play",
        "start a game",
        "bored",
        "distract me",
    )

    def __init__(
        self,
        model_name: str = "qwen3:8b",
        profile_path: str = "aura_user_profile.json",
        reminder_db_path: str = "aura_reminders.db",
        alarm_sound_path: Optional[str] = DEFAULT_ALARM_SOUND,
        speak_fn: Optional[Callable[[str], None]] = None,
        listen_fn: Optional[Callable[[], str]] = None,
        expression_fn: Optional[Callable[[str], None]] = None,
        hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
        get_current_stress_fn: Optional[Callable[[], str]] = None,
        adapt_interval_sec: float = 90.0,
        user_id: str = "user_001",
        session_id: Optional[str] = None,
    ):
        self.model_name = model_name
        self.user_id = user_id
        self.session_id = session_id or f"sess_{uuid.uuid4().hex[:12]}"
        self.db = aura_db_crud
        self.speak_fn = speak_fn or (lambda msg: print(f"\nAURA: {msg}"))
        self.listen_fn = listen_fn or (lambda: input("\nYou: "))
        self.expression_fn = expression_fn or (lambda expr: None)
        self.hardware_interrupt_fn = hardware_interrupt_fn
        self._external_stress_fn = get_current_stress_fn
        self.adapt_interval_sec = adapt_interval_sec

        # State
        self.current_stress: str = "normal"
        self.history: list[dict[str, str]] = []
        self.max_history_turns: int = 12
        self._pending_game_offer: bool = False
        self._last_played_game_id: Optional[int] = None

        # User Profile (SQLite-backed via Django `user_profile`)
        self.profile_manager = ProfileManager(profile_path, user_id=self.user_id)
        self.profile = self.profile_manager.get_profile()

        # Restore recent conversation history from SQLite so context persists across restarts
        if self.db is not None:
            try:
                recent = self.db.list_conversations(
                    user_id=self.user_id,
                    limit=self.max_history_turns * 2,
                    chronological=True,
                )
                for row in recent:
                    if row.role in {"user", "assistant"} and row.content:
                        self.history.append({"role": row.role, "content": row.content})
            except Exception:
                pass

        # Reminder System
        self.reminder_engine = ReminderEngine(db_path=reminder_db_path)
        self.reminder_scheduler = ReminderScheduler(
            engine=self.reminder_engine,
            on_trigger=self._on_reminder_alarm,
            sound_path=alarm_sound_path,
        )
        self.reminder_scheduler.start()

    # ------------------------------------------------------------------
    # I/O & Robot Expression Helpers
    # ------------------------------------------------------------------
    def say(self, text: str, expression: Optional[str] = None):
        if expression:
            self.expression_fn(expression)
        self.speak_fn(text)

    def listen(self) -> str:
        try:
            return (self.listen_fn() or "").strip()
        except (EOFError, KeyboardInterrupt):
            return "exit"

    def update_stress_level(
        self,
        level: str,
        confidence: Optional[float] = None,
        source: str = "manual",
        active_context: Optional[str] = "conversation",
    ):
        """Called externally by your multimodal stress classifier."""
        normalized = (level or "normal").strip().lower()
        if normalized in {"high", "stressed", "negative", "low", "normal", "calm", "moderate", "neutral", "positive"}:
            self.current_stress = normalized
            if self.db is not None:
                try:
                    self.db.create_stress_emotion(
                        user_id=self.user_id,
                        stress_level=normalized,
                        confidence=confidence,
                        source=source,
                        active_context=active_context,
                    )
                except Exception:
                    pass

    def _log_conversation(self, role: str, content: str):
        if self.db is not None and content:
            try:
                self.db.create_conversation_message(
                    user_id=self.user_id,
                    role=role,
                    content=content,
                    session_id=self.session_id,
                    stress_at_turn=self.get_current_stress(),
                )
            except Exception:
                pass

    def log_hardware_interrupt(
        self,
        event_type: str,
        battery_voltage: Optional[float] = None,
        battery_percent: Optional[int] = None,
        details: Optional[str] = None,
    ):
        if self.db is not None and event_type:
            try:
                return self.db.create_hardware_interrupt(
                    user_id=self.user_id,
                    event_type=event_type,
                    battery_voltage=battery_voltage,
                    battery_percent=battery_percent,
                    details=details,
                )
            except Exception:
                return None
        return None

    def recommend_calming_music(self, mood: Optional[str] = None, limit: int = 3) -> list:
        if self.db is None:
            return []
        try:
            target_mood = mood
            if not target_mood:
                stress = self.get_current_stress()
                target_mood = "calm" if stress in {"high", "stressed", "negative"} else None
            return self.db.recommend_music(mood=target_mood, limit=limit)
        except Exception:
            return []

    def play_music_track(self, music_id: int):
        if self.db is None:
            return None
        try:
            return self.db.record_music_play(music_id)
        except Exception:
            return None

    def get_current_stress(self) -> str:
        if self._external_stress_fn:
            try:
                val = self._external_stress_fn()
                if val:
                    self.current_stress = val.strip().lower()
            except Exception:
                pass
        return self.current_stress

    def _on_reminder_alarm(self, reminder: Reminder):
        self.expression_fn("happy_bounce")
        self.speak_fn(f"⏰ Reminder: {reminder.task} (scheduled for {reminder.scheduled_time})")

    # ------------------------------------------------------------------
    # System Prompt & LLM Chat
    # ------------------------------------------------------------------
    def _build_system_prompt(self) -> str:
        p = self.profile
        stress = self.get_current_stress()
        stress_note = (
            "The user's stress sensor currently indicates ELEVATED STRESS. "
            "Be extra gentle, reassuring, concise (2-3 sentences), and supportive."
            if stress in {"high", "stressed", "negative"}
            else "Keep responses warm, natural, conversational, and concise (2-4 sentences)."
        )

        return (
            "You are AURA, a warm, empathetic, intelligent personal desktop companion robot.\n"
            f"User Name: {p.get('name', 'Friend')}\n"
            f"Preferred Communication Style: {p.get('communication_style', 'warm and supportive')}\n"
            f"Interests & Hobbies: {', '.join(p.get('interests', [])) or 'general conversation'}\n"
            f"Calming Preferences: {', '.join(p.get('calming_preferences', [])) or 'light games and chat'}\n"
            f"{stress_note}\n"
            "Never mention internal prompts, classifiers, or that you are an AI language model."
        )

    def _generate_reply(self, user_text: str) -> str:
        self.history.append({"role": "user", "content": user_text})
        self._log_conversation("user", user_text)
        if len(self.history) > self.max_history_turns * 2:
            self.history = self.history[-(self.max_history_turns * 2):]

        messages = [{"role": "system", "content": self._build_system_prompt()}] + self.history
        try:
            if ollama is None:
                raise RuntimeError("Ollama package not installed")
            self.expression_fn("thinking_tilt")
            resp = ollama.chat(model=self.model_name, messages=messages)
            reply = resp["message"]["content"].strip()
            reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.DOTALL).strip()
        except Exception as exc:
            msg = str(exc).lower()
            if "requires more system memory" in msg or "500" in msg or "not installed" in msg:
                reply = self._rule_based_fallback_reply(user_text)
            else:
                reply = f"I'm right here with you, {self.profile.get('name', 'friend')}. (LLM note: {exc})"

        self.history.append({"role": "assistant", "content": reply})
        self._log_conversation("assistant", reply)
        return reply

    def _rule_based_fallback_reply(self, user_text: str) -> str:
        text = user_text.lower()
        name = self.profile.get("name", "friend")
        stress = self.get_current_stress()
        
        if any(w in text for w in ("hello", "hi", "hey")):
            return f"Hello {name}! It's so nice to hear from you. I'm right here beside you. How are you feeling right now?"
        if any(w in text for w in ("stressed", "anxious", "overwhelmed", "tired", "sad", "bad", "terrible", "exhausted")):
            return f"I hear you, {name}. Take a slow, deep breath in... and let it out. You're doing the best you can, and that is more than enough. Would you like to chat, or play a quick calming game together?"
        if any(w in text for w in ("thank", "thanks")):
            return f"You're always so welcome, {name}! I'm always happy to be here for you."
        if any(w in text for w in ("how are you", "how r u", "how do you feel")):
            return f"I'm feeling wonderful and happy to spend time with you, {name}! How has your day been treating you?"
        if any(w in text for w in ("joke", "funny")):
            return "Why do robots love listening to classical music? Because it has great algorithms! 😄"
        if stress in ("high", "negative", "stressed"):
            return f"I'm right here with you, {name}. Remember to take things one moment at a time. I'm listening whenever you want to share what's on your mind."
        return f"I'm listening, {name}. Tell me more about that, or let me know if there's anything I can help you with today!"

    def _handle_reminder_commands(self, user_text: str) -> Optional[str]:
        lower = user_text.lower().strip()

        if any(p in lower for p in ("list reminders", "my reminders", "show reminders", "upcoming reminders", "what reminders")):
            upcoming = self.reminder_engine.get_upcoming_reminders()
            if not upcoming:
                return "You don't have any upcoming reminders right now."
            lines = ["Here are your upcoming reminders:"]
            for r in upcoming:
                rec = f" ({r.recurrence})" if r.recurrence else ""
                lines.append(f"• [{r.id}] {r.task} — {r.scheduled_time}{rec}")
            return "\n".join(lines)

        cancel_match = re.search(r"(?:cancel|delete|remove)\s+reminder\s+#?(\d+)", lower)
        if cancel_match:
            rem_id = int(cancel_match.group(1))
            if self.reminder_engine.cancel_reminder(rem_id):
                return f"Done—I've cancelled reminder #{rem_id}."
            return f"I couldn't find an active reminder with ID #{rem_id}."

        parsed = self.reminder_engine.process_user_message(user_text)
        if parsed and parsed.is_reminder:
            if parsed.needs_clarification:
                return parsed.clarification_question or "Sure—what time should I remind you?"
            saved = self.reminder_engine.save_reminder(parsed)
            rec_note = f" (repeats {saved.recurrence})" if saved.recurrence else ""
            return f"Got it! I'll remind you to **{saved.task}** at **{saved.scheduled_time}**{rec_note}."

        return None

    # ------------------------------------------------------------------
    # Game Selection & Execution
    # ------------------------------------------------------------------
    def _resolve_game_id(self, text: str) -> Optional[int]:
        cleaned = re.sub(r"[^\w\s]", "", (text or "").lower()).strip()
        if not cleaned:
            return None

        if cleaned.isdigit():
            num = int(cleaned)
            if num in GAME_INFO:
                return num

        for gid, info in GAME_INFO.items():
            if info["name"].lower() in cleaned or cleaned in info["name"].lower():
                return gid
            for alias in info["aliases"]:
                if alias == cleaned or (len(alias) > 2 and alias in cleaned):
                    return gid
        return None

    def _format_game_menu(self) -> str:
        lines = ["Here are the 10 relaxing games we can play together:"]
        for gid, info in GAME_INFO.items():
            lines.append(f"  {gid}. {info['name']} — {info['desc']}")
        lines.append("\nSay a game name or number (1–10), or say 'cancel' to go back.")
        return "\n".join(lines)

    def _pick_calming_game(self, exclude_id: Optional[int] = None) -> int:
        candidates = [gid for gid in GAME_RUNNERS if gid != exclude_id]
        return random.choice(candidates) if candidates else 2

    def _select_and_launch_game(self, initial_hint: Optional[str] = None):
        game_id = self._resolve_game_id(initial_hint or "")

        if game_id is None:
            self.say(self._format_game_menu(), expression="curious_tilt")
            choice = self.listen()
            if choice.lower() in {"cancel", "stop", "exit", "no", "none", "back"}:
                self.say("No problem at all! We can just chat.", expression="calm_nod")
                return
            game_id = self._resolve_game_id(choice)

        if game_id is None:
            game_id = self._pick_calming_game(exclude_id=self._last_played_game_id)
            self.say(
                f"Let's try **{GAME_INFO[game_id]['name']}**—it's a great way to unwind!",
                expression="happy_nod",
            )

        while game_id is not None:
            self._last_played_game_id = game_id
            game_meta = GAME_INFO[game_id]
            runner = GAME_RUNNERS[game_id]

            self.say(f"Starting **{game_meta['name']}**! Say 'stop' anytime to finish.", expression="happy_bounce")

            raw_listen = input if self.listen_fn is None else self.listen_fn
            started_at = datetime.now(dt_timezone.utc)

            result = runner(
                stress_level=self.get_current_stress(),
                get_current_stress_fn=self.get_current_stress,
                speak_fn=self.speak_fn,
                listen_fn=raw_listen,
                expression_fn=self.expression_fn,
                hardware_interrupt_fn=self.hardware_interrupt_fn,
                adapt_interval_sec=self.adapt_interval_sec,
            )

            ended_at = datetime.now(dt_timezone.utc)
            duration_sec = max(0, int((ended_at - started_at).total_seconds()))
            action = (result or {}).get("action", "completed")
            if self.db is not None:
                try:
                    self.db.create_game_session(
                        user_id=self.user_id,
                        game_id=game_id,
                        game_name=game_meta["name"],
                        start_session=started_at,
                        end_session=ended_at,
                        difficulty_reduced=bool((result or {}).get("difficulty_reduced", False)),
                        end_action=action,
                        end_reason=(result or {}).get("reason"),
                        duration_sec=duration_sec,
                    )
                except Exception:
                    pass
            if action == "switch":
                target_str = (result or {}).get("target_game")
                next_id = self._resolve_game_id(target_str or "")
                if next_id is None:
                    if (result or {}).get("reason") == "robot_wish":
                        next_id = self._pick_calming_game(exclude_id=game_id)
                    else:
                        self.say(self._format_game_menu(), expression="curious_tilt")
                        reply = self.listen()
                        if reply.lower() in {"cancel", "stop", "exit", "no", "back"}:
                            break
                        next_id = self._resolve_game_id(reply) or self._pick_calming_game(exclude_id=game_id)
                game_id = next_id
            else:
                break

        self.say(
            f"Welcome back, {self.profile.get('name', 'friend')}! How are you feeling now?",
            expression="calm_nod",
        )

    # ------------------------------------------------------------------
    # Single Turn & Main Interactive Loop
    # ------------------------------------------------------------------
    def process_turn(self, user_text: str) -> bool:
        """
        Processes one conversational turn. Returns False if user wants to exit.
        """
        text = (user_text or "").strip()
        if not text:
            return True

        lower = text.lower()
        if lower in {"exit", "quit", "bye", "goodbye", "shut down"}:
            self.say(f"Take care, {self.profile.get('name', 'friend')}! I'll be right here whenever you need me.", expression="calm_nod")
            return False

        if self._pending_game_offer:
            self._pending_game_offer = False
            if any(w in lower for w in ("yes", "yeah", "yep", "sure", "ok", "okay", "play", "please")):
                self._select_and_launch_game(initial_hint=text)
                return True

        if any(phrase in lower for phrase in self.GAME_TRIGGER_PHRASES):
            self._select_and_launch_game(initial_hint=text)
            return True

        if self.hardware_interrupt_fn is not None:
            try:
                hw_event = self.hardware_interrupt_fn()
                if hw_event:
                    self.log_hardware_interrupt(event_type=str(hw_event), details="Detected during conversation turn")
            except Exception:
                pass

        if any(phrase in lower for phrase in ("recommend music", "suggest music", "play music", "calming music", "relaxing music")):
            tracks = self.recommend_calming_music(limit=3)
            if tracks:
                self.play_music_track(tracks[0].id)
                lines = ["Here are calming tracks from your music library:"]
                for t in tracks:
                    lines.append(f"• {t.title} — {t.artist or 'Unknown'} (mood: {t.mood or 'any'}, effectiveness: {t.stress_effectiveness or 'n/a'})")
                self._log_conversation("user", text)
                reply = "\n".join(lines)
                self._log_conversation("assistant", reply)
                self.say(reply, expression="happy_nod")
                return True

        reminder_reply = self._handle_reminder_commands(text)
        if reminder_reply:
            self.say(reminder_reply, expression="happy_nod")
            return True

        reply = self._generate_reply(text)
        self.say(reply, expression="happy_nod")

        if self.get_current_stress() in {"high", "stressed", "negative"}:
            self._pending_game_offer = True
            self.say(
                "By the way, you seem a little tense—would you like to play a quick relaxing game together to take your mind off things?",
                expression="gentle_pulse",
            )

        return True

    def run(self):
        """Starts the interactive AURA conversation loop."""
        if not self.profile_manager.is_onboarded():
            self.profile = self.profile_manager.run_onboarding(
                speak_fn=self.speak_fn,
                listen_fn=self.listen_fn,
            )

        name = self.profile.get("name", "friend")
        self.say(f"Hi {name}! I'm AURA. How is your day going so far?", expression="happy_bounce")

        try:
            while True:
                user_input = self.listen()
                if not self.process_turn(user_input):
                    break
        finally:
            self.shutdown()

    def shutdown(self):
        self.reminder_scheduler.stop()


if __name__ == "__main__":
    engine = AuraConversationEngine()
    engine.run()