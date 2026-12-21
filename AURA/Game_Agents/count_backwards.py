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


def count_backwards(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Count Backwards",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    data = {}

    def _reduce_diff():
        old_diff = data.get("diff", 1)
        if old_diff > 1:
            new_diff = max(1, old_diff // 2)
            data["diff"] = new_diff
            return f"Let's ease the step down from {old_diff} to {new_diff} so it's super relaxing."
        return "Let's take our time—no rush at all on each step."

    try:
        # Get preferred starting number (core negotiation preserved)
        while True:
            try:
                text2 = int(session.ask("What number do you prefer? "))
                if text2 > 10:
                    session.say("Isn't that a bit too much?", expression="curious_tilt")
                    text3 = session.ask().lower()
                    if "i" in text3 and "want" in text3:
                        session.say("Ok, you got yourself a deal", expression="happy_nod")
                        data["num"] = text2
                        break
                    else:
                        session.say("Ok, try suggesting a number between 1 and 10")
                elif text2 < 0:
                    session.say("I don't think using negative numbers is a good idea", expression="curious_tilt")
                    text4 = session.ask().lower()
                    if "i" in text4 and "want" in text4:
                        session.say("Ok, you got yourself a deal", expression="happy_nod")
                        data["num"] = text2
                        break
                else:
                    session.say("Ok, we will go with that number", expression="happy_nod")
                    data["num"] = text2
                    break
            except ValueError:
                session.say("Please enter a valid number.")

        # Get preferred difference (core flow preserved)
        while True:
            random_start = random.randint(100, 500)
            session.say(f"Ok, you can start from {random_start}", expression="curious_tilt")
            user4 = session.ask().lower()

            if "no" in user4 or "don't" in user4:
                user5 = session.ask("Ok, which number do you prefer? ")
                if user5.isnumeric():
                    data["diff"] = int(user5)
                    if data["diff"] > 0:
                        session.say("Ok, we will go with that number", expression="happy_nod")
                        break
            else:
                numbers = [int(x) for x in user4.split() if x.isnumeric()]
                if numbers:
                    data["diff"] = numbers[0]
                    session.say("Cool, let's start the game", expression="happy_bounce")
                    break

        def game1(new_num):
            while True:
                session.check_stress_adaptation(on_reduce_difficulty=_reduce_diff)
                while True:
                    try:
                        user = int(session.ask())
                        if user == new_num - data["diff"]:
                            new_num = new_num - data["diff"]
                            session.say("Good, now my turn", expression="happy_nod")
                            break
                        else:
                            session.say("Sorry but the answer is wrong, can you try again", expression="gentle_pulse")
                    except ValueError:
                        session.say("Please enter a number.")

                new_num = new_num - data["diff"]
                session.react("thinking_tilt")
                time.sleep(random.randint(1, 3))
                session.say(str(new_num))
                if new_num <= 0:
                    session.say("Game over!", expression="celebrate")
                    break

        def game2(new_num):
            while True:
                session.check_stress_adaptation(on_reduce_difficulty=_reduce_diff)
                new_num = new_num - data["diff"]
                session.react("thinking_tilt")
                time.sleep(random.randint(1, 3))
                session.say(str(new_num))
                if new_num <= 0:
                    session.say("Game over multidispatch!", expression="celebrate")
                    break

                while True:
                    try:
                        user = int(session.ask())
                        if user == new_num - data["diff"]:
                            new_num = new_num - data["diff"]
                            session.say("Good, now my turn", expression="happy_nod")
                            break
                        else:
                            session.say("Sorry but the answer is wrong, can you try again", expression="gentle_pulse")
                    except ValueError:
                        session.say("Please enter a number.")

        text = session.ask("Should I start or will you start? ").lower()
        new_num = data["num"]
        session.say(str(new_num))

        if "i" in text:
            game1(new_num)
        else:
            game2(new_num)

        return {"action": "completed"}
    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    count_backwards()
