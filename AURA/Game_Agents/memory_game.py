import os
import random
import threading
import time
from typing import Callable, Optional

words = [
    "apple", "banana", "orange", "mango", "grape", "watermelon", "pineapple",
    "strawberry", "cherry", "peach", "pear", "lemon", "coconut", "papaya",
    "guava", "kiwi", "avocado", "plum", "fig", "pomegranate",

    "pizza", "burger", "sandwich", "noodles", "pasta", "rice", "bread",
    "cheese", "cake", "cookie", "chocolate", "icecream", "donut", "popcorn",
    "pancake", "waffle", "biscuit", "salad", "soup", "omelette",

    "dog", "cat", "lion", "tiger", "elephant", "giraffe", "zebra",
    "monkey", "gorilla", "bear", "wolf", "fox", "deer", "rabbit",
    "horse", "cow", "goat", "sheep", "pig", "camel", "kangaroo",
    "panda", "koala", "penguin", "eagle", "parrot", "owl", "peacock",
    "sparrow", "crow", "duck", "swan", "chicken", "turtle", "snake",
    "crocodile", "lizard", "frog", "fish", "shark", "whale", "dolphin",
    "octopus", "jellyfish", "crab", "butterfly", "bee", "ant", "spider",

    "table", "chair", "sofa", "bed", "pillow", "blanket", "lamp",
    "mirror", "clock", "door", "window", "curtain", "carpet", "shelf",
    "drawer", "cupboard", "bucket", "basket", "bottle", "box",
    "umbrella", "backpack", "wallet", "key", "lock", "bell", "candle",

    "book", "pencil", "pen", "eraser", "notebook", "ruler", "marker",
    "scissors", "stapler", "paper", "folder", "calculator", "calendar",
    "dictionary", "newspaper", "magazine", "letter", "envelope", "map",

    "phone", "laptop", "computer", "tablet", "keyboard", "mouse",
    "monitor", "camera", "television", "radio", "speaker", "headphones",
    "microphone", "charger", "battery", "printer", "robot", "drone",
    "console", "controller", "projector", "watch",

    "car", "bus", "train", "truck", "taxi", "bicycle", "motorcycle",
    "scooter", "airplane", "helicopter", "ship", "boat", "submarine",
    "rocket", "tractor", "ambulance", "firetruck", "tram", "metro",

    "sun", "moon", "star", "cloud", "rain", "snow", "wind", "storm",
    "rainbow", "thunder", "lightning", "river", "lake", "ocean",
    "mountain", "hill", "valley", "island", "beach", "desert",
    "forest", "jungle", "waterfall", "volcano", "cave", "island",

    "tree", "flower", "rose", "lotus", "sunflower", "grass", "leaf",
    "branch", "root", "seed", "mushroom", "cactus", "bamboo", "palm",

    "shirt", "pants", "jacket", "shoes", "socks", "hat", "cap",
    "scarf", "gloves", "belt", "tie", "dress", "skirt", "shorts",
    "sweater", "coat", "uniform", "helmet", "sunglasses",

    "football", "cricket", "basketball", "tennis", "badminton", "hockey",
    "baseball", "volleyball", "golf", "boxing", "swimming", "running",
    "cycling", "skateboard", "surfboard", "bat", "ball", "racket",
    "goal", "medal", "trophy", "whistle",

    "king", "queen", "prince", "princess", "wizard", "witch", "dragon",
    "pirate", "knight", "soldier", "detective", "doctor", "teacher",
    "chef", "pilot", "farmer", "artist", "musician", "scientist",
    "engineer", "astronaut", "firefighter", "police", "superhero",

    "castle", "palace", "school", "hospital", "library", "museum",
    "restaurant", "airport", "station", "stadium", "theater", "cinema",
    "park", "garden", "market", "shop", "hotel", "farm", "factory",
    "office", "laboratory", "prison", "temple", "church", "mosque",

    "red", "blue", "green", "yellow", "orange", "purple", "pink",
    "black", "white", "brown", "silver", "gold", "circle", "square",
    "triangle", "star", "heart", "diamond", "arrow",

    "fire", "water", "earth", "air", "ice", "smoke", "shadow",
    "light", "energy", "magic", "dream", "music", "sound", "silence",
    "secret", "mystery", "treasure", "adventure", "journey", "island",

    "hammer", "screwdriver", "knife", "fork", "spoon", "plate", "glass",
    "cup", "bowl", "pan", "pot", "key", "rope", "chain", "hammer",
    "brush", "comb", "soap", "towel", "toothbrush", "toothpaste",

    "diamond", "gold", "silver", "coin", "money", "crown", "ring",
    "necklace", "bracelet", "medal", "ticket", "passport", "card",

    "forest", "castle", "island", "cave", "volcano", "desert",
    "mountain", "river", "ocean", "village", "city", "kingdom",
    "planet", "galaxy", "universe", "moon", "space", "station",

    "smile", "laugh", "friend", "family", "school", "holiday", "party",
    "birthday", "festival", "game", "story", "movie", "song", "dance",
    "joke", "puzzle", "riddle", "memory", "dream", "secret"
]


def load_english_words(fallback_words: list[str] | None = None) -> list[str]:
    """
    Loads English words from NLTK's `words` corpus (downloading if needed),
    falling back cleanly to `fallback_words` if NLTK is unavailable.
    """
    base = list(fallback_words or words)
    try:
        import nltk
        from nltk.corpus import words as nltk_words

        try:
            corpus = nltk_words.words()
        except LookupError:
            nltk.download("words", quiet=True)
            corpus = nltk_words.words()

        cleaned = sorted({w.strip().lower() for w in corpus if w.isalpha() and 2 <= len(w) <= 12})
        if cleaned:
            return cleaned
    except Exception:
        pass
    return base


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


def memory_game(
    words_list: Optional[list[str]] = None,
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Memory Game",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    active_words = words_list if words_list is not None else load_english_words(words)
    diff_state = {"min_len": 5, "max_len": 10, "max_num": 50, "view_sec": 5}

    def _reduce_difficulty():
        diff_state["min_len"] = 3
        diff_state["max_len"] = 5
        diff_state["max_num"] = 20
        diff_state["view_sec"] = 7
        return "Let's shorten the sequence to 3–5 items and give you a little extra time to look."

    def game(words_list):
        playing = True
        while playing:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            sequence = []
            number = random.randint(diff_state["min_len"], diff_state["max_len"])

            while len(sequence) < number:
                if random.choice([True, False]):
                    sequence.append(random.choice(words_list))
                else:
                    sequence.append(random.randint(1, diff_state["max_num"]))

            session.say("\nRemember this sequence:", expression="curious_tilt")
            session.say(str(sequence))
            time.sleep(diff_state["view_sec"])
            os.system("cls" if os.name == "nt" else "clear")

            ind = random.randrange(len(sequence))
            let = random.choice(words_list)
            num = random.randint(1, diff_state["max_num"])

            questions = [
                f"What is the {ind + 1} item in the list?",
                f"Is {let} there in the list? (yes/no)",
                f"Is {num} there in the list? (yes/no)",
            ]

            question_number = random.randrange(3)
            answer = session.ask(questions[question_number]).lower().strip()

            if question_number == 0:
                if answer == str(sequence[ind]).lower():
                    session.say("Correct!", expression="celebrate")
                else:
                    session.say("Incorrect!", expression="gentle_pulse")
                    playing = False
            elif question_number == 1:
                if (answer == "yes" and let in sequence) or (answer == "no" and let not in sequence):
                    session.say("Correct!", expression="celebrate")
                else:
                    session.say("Incorrect!", expression="gentle_pulse")
                    playing = False
            elif question_number == 2:
                if (answer == "yes" and num in sequence) or (answer == "no" and num not in sequence):
                    session.say("Correct!", expression="celebrate")
                else:
                    session.say("Incorrect!", expression="gentle_pulse")
                    playing = False

    try:
        text = session.ask("Should I start or will you start? ")
        if "i" in text.lower():
            game(active_words)
        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    memory_game()