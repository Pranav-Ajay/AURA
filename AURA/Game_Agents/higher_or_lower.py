import random
import threading
import time
from typing import Callable, Optional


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


def higher_or_lower(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Higher or Lower",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    secret_state = {"target": 0, "low": 1, "high": 100}

    def _reduce_secret_range():
        target = secret_state["target"]
        if not target:
            return "Let's keep it nice and easy—take your time guessing."
        span = max(10, (secret_state["high"] - secret_state["low"]) // 2)
        new_low = max(1, target - random.randint(2, span))
        new_high = min(100, target + random.randint(2, span))
        if new_low <= target <= new_high:
            secret_state["low"] = new_low
            secret_state["high"] = new_high
            return f"Let's narrow it down to between {new_low} and {new_high} to make it easier."
        return "Let's take it easy—no pressure on each guess."

    def game1():
        range_list = []
        final_number = 0
        num = "1234567890"

        # Get the range from the user
        while True:
            text1 = session.ask("Give me a range: ")
            for i in text1:
                if i.isnumeric():
                    range_list.append(int(i))
                    break
            if len(range_list) >= 2:
                break
            session.say("Sorry, could you try it again", expression="curious_tilt")

        low = range_list[0]
        high = range_list[-1]

        # AURA guesses the number
        while low <= high:
            session.check_stress_adaptation()
            session.react("thinking_tilt")
            final_number = random.randint(low, high)
            session.say(str(final_number))
            text2 = session.ask().lower().strip()

            if text2 == "lower":
                high = final_number - 1
            elif text2 == "higher":
                low = final_number + 1
            elif text2 == "correct":
                session.say("Yay!", expression="celebrate")
                break

        # User guesses AURA's number
        final_number = random.randint(1, 100)
        secret_state["target"] = final_number
        secret_state["low"] = 1
        secret_state["high"] = 100
        session.say("I have picked a number between 1 and 100. Guess it!", expression="happy_nod")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_secret_range)
            text3 = session.ask().strip()
            if text3.isnumeric():
                guess = int(text3)
                if guess == final_number:
                    session.say("Correct", expression="celebrate")
                    break
                elif guess < final_number:
                    session.say("higher", expression="curious_tilt")
                elif guess > final_number:
                    session.say("Lower", expression="curious_tilt")
            else:
                session.say("Please enter a valid number.")

    def game2():
        range_list = []
        final_number = 0
        num = "1234567890"

        # User guesses AURA's number
        final_number = random.randint(1, 100)
        secret_state["target"] = final_number
        secret_state["low"] = 1
        secret_state["high"] = 100
        session.say("I have picked a number between 1 and 100. Guess it!", expression="happy_nod")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_secret_range)
            text3 = session.ask().strip()
            if text3.isnumeric():
                guess = int(text3)
                if guess == final_number:
                    session.say("Correct", expression="celebrate")
                    break
                elif guess < final_number:
                    session.say("higher", expression="curious_tilt")
                elif guess > final_number:
                    session.say("Lower", expression="curious_tilt")
            else:
                session.say("Please enter a valid number.")

        # Get the range for AURA's guessing
        while True:
            text1 = session.ask("Give me a range: ")
            for i in text1:
                if i.isnumeric():
                    range_list.append(int(i))
                    break
            if len(range_list) >= 2:
                break
            session.say("Sorry, could you try it again", expression="curious_tilt")

        high = range_list[-1]
        low = range_list[0]

        # AURA guesses the number
        while low <= high:
            session.check_stress_adaptation()
            session.react("thinking_tilt")
            final_number = random.randint(low, high)
            session.say(str(final_number))
            text2 = session.ask().lower().strip()

            if text2 == "lower":
                high = final_number - 1
            elif text2 == "higher":
                low = final_number + 1
            elif text2 == "correct":
                session.say("Yay!", expression="celebrate")
                break

    try:
        session.say("Should I start or will you start?", expression="curious_tilt")
        text1 = session.ask().lower()

        if "i" in text1:
            game1()
        elif "u" in text1 or "you" in text1:
            game2()

        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    higher_or_lower()