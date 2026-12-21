import math
import random
import threading
import time
from typing import Callable, Optional

valid_clues = []

MATH_DOUBT_EXPLANATIONS = {
    "palindrome": "A palindrome number reads the same forward and backward—like 121 or 44.",
    "prime": "A prime number is greater than 1 and only divisible by 1 and itself—like 2, 3, 5, 7, or 11.",
    "composite": "A composite number has more than two factors (it can be divided evenly by numbers other than 1 and itself)—like 4, 6, 8, or 9.",
    "even": "An even number is divisible by 2 with no remainder—ending in 0, 2, 4, 6, or 8.",
    "odd": "An odd number is not divisible by 2—ending in 1, 3, 5, 7, or 9.",
    "square": "A perfect square is a whole number multiplied by itself—like 4 (2x2), 9 (3x3), 16 (4x4), or 25 (5x5).",
    "cube": "A perfect cube is a whole number multiplied by itself three times—like 8 (2x2x2) or 27 (3x3x3).",
    "ascending": "Ascending digits go from smaller to larger left to right—like 135 or 248.",
    "descending": "Descending digits go from larger to smaller left to right—like 752 or 941.",
    "divisible": "Being divisible by a number means dividing by it leaves no remainder (for example, 15 is divisible by 3).",
    "multiple": "A multiple of a number is what you get when you multiply that number by a whole number (for example, multiples of 5 are 5, 10, 15, 20...).",
}


def explain_math_doubt(text: str) -> Optional[str]:
    cleaned = (text or "").lower().strip()
    doubt_cues = ("what is", "what are", "what does", "meaning of", "explain", "define", "doubt", "huh", "?")
    if not any(cue in cleaned for cue in doubt_cues):
        return None

    for key, explanation in MATH_DOUBT_EXPLANATIONS.items():
        if key in cleaned:
            return explanation

    return (
        "No worries! You can ask about terms like palindrome, prime, composite, even, odd, "
        "perfect square, perfect cube, ascending/descending digits, or multiples/divisors."
    )


def clues(number, simple_mode: bool = False):
    digits = str(number)
    global valid_clues
    valid_clues = []

    if simple_mode:
        if len(digits) == 1:
            valid_clues.append("I am a 1-digit number")
        elif len(digits) == 2:
            valid_clues.append("I am a 2-digit number")
        elif len(digits) == 3:
            valid_clues.append("I am a 3-digit number")

        if number % 2 == 0:
            valid_clues.append("I am even")
        else:
            valid_clues.append("I am odd")

        digit = random.choice(digits)
        valid_clues.append(f"I contain the digit {digit}")
        return random.choice(valid_clues)

    if len(digits) == 1:
        valid_clues.append("I am a 1-digit number")
    elif len(digits) == 2:
        valid_clues.append("I am a 2-digit number")
    elif len(digits) == 3:
        valid_clues.append("I am a 3-digit number")

    if number % 2 == 0:
        valid_clues.append("I am even")
    else:
        valid_clues.append("I am odd")

    if number > 1:
        prime = True
        for i in range(2, math.isqrt(number) + 1):
            if number % i == 0:
                prime = False
                break
        if prime:
            valid_clues.append("I am a prime number")
        else:
            valid_clues.append("I am a composite number")

    square_root = math.isqrt(number)
    if square_root ** 2 == number:
        valid_clues.append("I am a perfect square")

    cube_root = round(number ** (1 / 3))
    if cube_root ** 3 == number:
        valid_clues.append("I am a perfect cube")

    if digits == digits[::-1]:
        valid_clues.append("I am a palindrome")

    if digits == ''.join(sorted(digits)) and len(set(digits)) > 1:
        valid_clues.append("I contain ascending digits")

    if digits == ''.join(sorted(digits, reverse=True)) and len(set(digits)) > 1:
        valid_clues.append("I contain descending digits")

    divisors = [i for i in range(2, 10) if number % i == 0]
    if divisors:
        divisor = random.choice(divisors)
        valid_clues.append(f"I am divisible by {divisor}")
        valid_clues.append(f"I am a multiple of {divisor}")

    digit_sum = sum(int(d) for d in digits)
    valid_clues.append(f"The sum of my digits is {digit_sum}")

    digit = random.choice(digits)
    valid_clues.append(f"I contain the digit {digit}")

    digits_not_present = [str(i) for i in range(10) if str(i) not in digits]
    if digits_not_present:
        digit = random.choice(digits_not_present)
        valid_clues.append(f"I do not contain the digit {digit}")

    return random.choice(valid_clues)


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


def Number_detective(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Number Detective",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    simple_state = {"simple_clues": False}

    def _reduce_difficulty():
        simple_state["simple_clues"] = True
        return "Let's keep the clues straightforward and relaxed—digit counts, even/odd, and clear hints."

    def game1():
        number = random.randint(1, 100)
        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            clue = clues(number, simple_mode=simple_state["simple_clues"])
            session.say(clue, expression="curious_tilt")
            while True:
                raw_ans = session.ask("What is my number? ")
                doubt_msg = explain_math_doubt(raw_ans)
                if doubt_msg:
                    session.say(doubt_msg, expression="happy_nod")
                    session.say(f"Current clue: {clue}")
                    continue
                try:
                    ans = int(raw_ans)
                    if ans == number:
                        session.say("Correct!!!", expression="celebrate")
                        return
                    else:
                        session.say("Sorry, try again", expression="gentle_pulse")
                        break
                except ValueError:
                    session.say("Please enter a valid number.")

    def game2():
        possible_numbers = list(range(1, 101))
        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            clue = session.ask("Give me a clue: ").lower().strip()

            doubt_msg = explain_math_doubt(clue)
            if doubt_msg:
                session.say(doubt_msg, expression="happy_nod")
                continue

            if "even" in clue:
                possible_numbers = [n for n in possible_numbers if n % 2 == 0]
            elif "odd" in clue:
                possible_numbers = [n for n in possible_numbers if n % 2 != 0]
            elif "prime" in clue:
                possible_numbers = [n for n in range(2, 101) if all(n % i != 0 for i in range(2, math.isqrt(n) + 1))]
            elif "composite" in clue:
                possible_numbers = [n for n in range(2, 101) if any(n % i == 0 for i in range(2, math.isqrt(n) + 1))]
            elif "divisible by" in clue or "multiple of" in clue:
                words_list = clue.split()
                try:
                    keyword_pos = words_list.index("by") if "by" in words_list else words_list.index("of")
                    val = int(words_list[keyword_pos + 1])
                    possible_numbers = [n for n in possible_numbers if n % val == 0]
                except (ValueError, IndexError):
                    session.say("Please provide a valid number.")
                    continue
            else:
                session.say("I don't understand that clue yet.", expression="curious_tilt")
                continue

            if possible_numbers:
                session.react("thinking_tilt")
                guess = random.choice(possible_numbers)
                session.say(f"I think your number is {guess}")
                answer = session.ask("Am I correct? ").lower().strip()
                if "yes" in answer or "correct" in answer:
                    session.say("I knew it! 😎", expression="celebrate")
                    break
                else:
                    session.say("Hmm... I need another clue.", expression="curious_tilt")
            else:
                session.say("That clue doesn't match any possible number.", expression="gentle_pulse")
                possible_numbers = list(range(1, 101))

    try:
        out = session.ask("Will you guess or should I guess? ").lower()
        if "i" in out:
            game1()
        elif "u" in out or "you" in out:
            game2()

        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    Number_detective()