import random
import threading
import time
from typing import Callable, Optional

Dataset = {
    "a": [
        # Animals
        "aardvark",
        "albatross",
        "alligator",
        "alpaca",
        "anaconda",
        "anchovy",
        "angelfish",
        "ant",
        "anteater",
        "antelope",
        "ape",
        "armadillo",

        # Objects
        "apple",
        "apricot",
        "anchor",
        "arrow",
        "axe",
        "armchair",
        "alarm Clock",
        "airplane",
        "album",
        "apron",
        "asphalt",
        "app",
        "avocado",
        "accordion",
        "aquarium"
    ],
    "b": [
        # Animals
        "baboon",
        "badger",
        "barracuda",
        "bat",
        "bear",
        "beaver",
        "bee",
        "beetle",
        "bison",
        "blackbird",
        "boar",
        "buffalo",
        "butterfly",

        # Objects
        "ball",
        "bat",
        "basket",
        "bottle",
        "book",
        "bag",
        "bucket",
        "blanket",
        "bell",
        "bread",
        "brush",
        "bulb",
        "butter",
        "bench",
        "bicycle"
    ],
    "c": [
        # Animals
        "camel",
        "canary",
        "capybara",
        "caribou",
        "cassowary",
        "cat",
        "caterpillar",
        "cattle",
        "centipede",
        "chameleon",
        "cheetah",
        "chicken",
        "chimpanzee",
        "chinchilla",
        "cobra",
        "cockroach",
        "cod",
        "cougar",
        "cow",
        "coyote",
        "crab",
        "crane",
        "crocodile",
        "crow",

        # Objects
        "car",
        "cat",
        "camera",
        "cup",
        "chair",
        "clock",
        "computer",
        "coin",
        "candle",
        "cabinet",
        "cake",
        "cap",
        "curtain",
        "cushion",
        "cable"
    ],
    "d": [
        # Animals
        "deer",
        "dingo",
        "dinosaur",
        "dog",
        "dolphin",
        "donkey",
        "dove",
        "dragonfly",
        "duck",

        # Objects
        "desk",
        "door",
        "drum",
        "doll",
        "diamond",
        "dice",
        "dish",
        "drawer",
        "drone",
        "dustbin",
        "duck",
        "diary",
        "drill",
        "dress"
    ],
    "e": [
        # Animals
        "eagle",
        "earthworm",
        "eel",
        "elephant",
        "elk",
        "emu",

        # Objects
        "egg",
        "engine",
        "envelope",
        "eraser",
        "earphones",
        "elevator",
        "extension Cord",
        "easel",
        "earrings",
        "eggplant",
        "electric Fan"
    ],
    "f": [
        # Animals
        "falcon",
        "ferret",
        "finch",
        "fish",
        "flamingo",
        "fly",
        "fox",
        "frog",

        # Objects
        "fan",
        "fork",
        "flower",
        "flag",
        "frame",
        "fire",
        "fence",
        "football",
        "fridge",
        "freezer",
        "file",
        "flashlight",
        "faucet",
        "feather",
        "flute"
    ],
    "g": [
        # Animals
        "gazelle",
        "gecko",
        "gerbil",
        "giraffe",
        "goat",
        "goose",
        "gorilla",
        "grasshopper",

        # Objects
        "glass",
        "gate",
        "glove",
        "guitar",
        "gift",
        "garden",
        "garbage Bin",
        "glue",
        "glasses",
        "game",
        "gold",
        "generator",
        "grill"
    ],
    "h": [
        # Animals
        "hamster",
        "hare",
        "hawk",
        "hedgehog",
        "hen",
        "hippopotamus",
        "hornet",
        "horse",
        "hummingbird",
        "hyena",

        # Objects
        "hammer",
        "hat",
        "helmet",
        "house",
        "hanger",
        "handbag",
        "headphones",
        "honey",
        "hose",
        "hoodie",
        "hook",
        "harp"
    ],
    "i": [
        # Animals
        "ibis",
        "iguana",

        # Objects
        "ice",
        "ice Cream",
        "ink",
        "iron",
        "ink Pen",
        "iD Card",
        "igloo",
        "ice Cube",
        "inhaler"
    ],
    "j": [
        # Animals
        "jackal",
        "jaguar",
        "jellyfish",

        # Objects
        "jar",
        "jacket",
        "jeans",
        "juicer",
        "jug",
        "jet",
        "jigsaw",
        "jewellery",
        "joystick"
    ],
    "k": [
        # Animals
        "kangaroo",
        "kingfisher",
        "koala",
        "komodo dragon",

        # Objects
        "key",
        "keyboard",
        "knife",
        "kettle",
        "kite",
        "kiwi",
        "knapsack",
        "kayak",
        "kitchen"
    ],
    "l": [
        # Animals
        "ladybug",
        "lemur",
        "leopard",
        "lion",
        "lizard",
        "llama",
        "lobster",
        "lynx",

        # Objects
        "lamp",
        "laptop",
        "leaf",
        "lock",
        "ladder",
        "lantern",
        "lemon",
        "luggage",
        "lens",
        "log"
    ],
    "m": [
        # Animals
        "macaw",
        "magpie",
        "manatee",
        "mandrill",
        "manta ray",
        "marten",
        "meerkat",
        "mink",
        "mole",
        "monkey",
        "moose",
        "mosquito",
        "moth",
        "mouse",
        "mule",

        # Objects
        "mouse",
        "mirror",
        "mug",
        "mat",
        "magazine",
        "microphone",
        "monitor",
        "motorcycle",
        "map",
        "mask",
        "medicine",
        "magnet"
    ],
    "n": [
        # Animals
        "narwhal",
        "newt",
        "nightingale",

        # Objects
        "needle",
        "notebook",
        "net",
        "napkin",
        "necklace",
        "newspaper",
        "nail",
        "nut",
        "noodles"
    ],
    "o": [
        # Animals
        "octopus",
        "opossum",
        "orangutan",
        "orca",
        "ostrich",
        "otter",
        "owl",
        "ox",
        "oyster",

        # Objects
        "orange",
        "oven",
        "oil",
        "onion",
        "oar",
        "ornament",
        "office Chair",
        "octopus Toy",
        "Omelette"
    ],
    "p": [
        # Animals
        "panda",
        "panther",
        "parrot",
        "peacock",
        "pelican",
        "penguin",
        "pheasant",
        "pig",
        "pigeon",
        "platypus",
        "polar bear",
        "pony",
        "porcupine",
        "porpoise",
        "prairie dog",
        "puma",
        "python",

        # Objects
        "pen",
        "pencil",
        "phone",
        "plate",
        "pillow",
        "paper",
        "pot",
        "pan",
        "paint",
        "printer",
        "pizza",
        "pumpkin",
        "puzzle",
        "pocket"
    ],
    "q": [
        # Animals
        "quail",

        # Objects
        "quilt",
        "queen Bed",
        "quiver",
        "quartz",
        "question Paper",
        "quiche"
    ],
    "r": [
        # Animals
        "rabbit",
        "raccoon",
        "ram",
        "rat",
        "raven",
        "reindeer",
        "rhinoceros",
        "robin",
        "rooster",

        # Objects
        "radio",
        "rope",
        "ring",
        "ruler",
        "rocket",
        "refrigerator",
        "rug",
        "remote",
        "rose",
        "robot"
    ],
    "s": [
        # Animals
        "salamander",
        "salmon",
        "scorpion",
        "seahorse",
        "seal",
        "shark",
        "sheep",
        "shrimp",
        "skunk",
        "sloth",
        "snail",
        "snake",
        "sparrow",
        "spider",
        "squid",
        "squirrel",
        "starfish",
        "stingray",
        "stork",
        "swan",

        # Objects
        "spoon",
        "sofa",
        "shoe",
        "shirt",
        "soap",
        "scissors",
        "screen",
        "stone",
        "stick",
        "stapler",
        "shelf",
        "switch",
        "screwdriver"
    ],
    "t": [
        # Animals
        "tapir",
        "tarantula",
        "termite",
        "tiger",
        "toad",
        "toucan",
        "turkey",
        "turtle",

        # Objects
        "table",
        "television",
        "toothbrush",
        "toothpaste",
        "toy",
        "towel",
        "truck",
        "train",
        "tent",
        "thermos",
        "tie",
        "tablet"
    ],
    "u": [
        # Objects
        "umbrella",
        "uniform",
        "uSB Drive",
        "utensil",
        "urn",
        "utility Knife",
        "ukulele"
    ],
    "v": [
        # Animals
        "vulture",

        # Objects
        "vacuum",
        "vent",
        "vest",
        "veil",
        "vase",
        "vehicle",
        "violin",
        "video Camera",
        "van",
        "vegetable",
        "volleyball"
    ],
    "w": [
        # Animals
        "walrus",
        "wasp",
        "weasel",
        "whale",
        "wolf",
        "wolverine",
        "wombat",
        "woodpecker",
        "worm",

        # Objects
        "washing Machine",
        "water",
        "wax",
        "wall",
        "well",
        "wallet",
        "watch",
        "window",
        "wheel",
        "whistle",
        "wire",
        "wood"
    ],
    "x": [
        # Objects
        "xylophone",
        "x-ray",
        "xbox",
        "xerox Machine"
    ],
    "y": [
        # Animals
        "yak",
        "yeti",

        # Objects
        "yacht",
        "yogurt",
        "yarn",
        "yo-yo",
        "yolk"
    ],
    "z": [
        # Animals
        "zebra",

        # Objects
        "zip",
        "zipper",
        "zucchini",
        "zero",
        "zombie",
        "zoo",
        "zebra Toy",
        "zinc",
        "zeppelin"
    ]
}

_NORMALIZED_DATASET = {
    ltr: [w.lower() for w in items]
    for ltr, items in Dataset.items()
}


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


def word_chain(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Word Chain",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    hint_state = {"show_hints": False}

    def _reduce_difficulty():
        hint_state["show_hints"] = True
        return "I'll give you a quick starting-letter word hint on your turn so it stays easy and fun."

    def _maybe_hint(start_letter: str, used: list[str]):
        if not hint_state["show_hints"]:
            return
        candidates = [w for w in _NORMALIZED_DATASET.get(start_letter, []) if w not in used]
        if candidates:
            session.say(f"Hint: starts with '{start_letter}', like '{random.choice(candidates)}'", expression="curious_tilt")

    def game1(target):
        used_words = []

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            word = session.ask("Ok please suggest any word")
            word1 = word.lower().strip()

            # Prevent empty input
            if word1 == "":
                session.say("Please enter a word.")
                continue

            if word1[0] in _NORMALIZED_DATASET and word1 in _NORMALIZED_DATASET[word1[0]]:
                # Prevent repeated word
                if word1 in used_words:
                    session.say("This word has already been used. Try another one.", expression="gentle_pulse")
                    continue

                target = word1
                used_words.append(target)

                # Check whether AURA can respond
                available_words = [
                    x for x in Dataset.get(target[-1], [])
                    if x.lower() not in used_words
                ]

                if len(available_words) == 0:
                    session.say("I don't have another word for this.", expression="curious_tilt")
                    session.say("You win!", expression="celebrate")
                    return

                new = random.choice(available_words)
                target = new
                used_words.append(target.lower())

                session.react("thinking_tilt")
                session.say(target, expression="happy_nod")
                break

            else:
                session.say("Seems to be incorrect,could you try once more", expression="gentle_pulse")

        while True:
            while True:
                session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
                _maybe_hint(target[-1].lower(), used_words)

                text = session.ask("Now your turn")
                text1 = text.lower().strip()

                # Prevent empty input
                if text1 == "":
                    session.say("Please enter a word.")
                    continue

                if text1[0] == target[-1].lower() and text1 in _NORMALIZED_DATASET.get(text1[0], []):
                    # Prevent repeated word
                    if text1 in used_words:
                        session.say("This word has already been used. Try another one.", expression="gentle_pulse")
                        continue

                    session.say("Good,Now my turn", expression="happy_nod")
                    target = text1
                    used_words.append(target)
                    break

                else:
                    session.say("Seems to be incorrect,could you try once more", expression="gentle_pulse")

            # AURA's turn
            available_words = [
                x for x in Dataset.get(target[-1], [])
                if x.lower() not in used_words
            ]

            if len(available_words) == 0:
                session.say("I don't have another word for this.", expression="curious_tilt")
                session.say("You win!", expression="celebrate")
                return

            session.react("thinking_tilt")
            target = random.choice(available_words)
            used_words.append(target.lower())

            session.say(target, expression="happy_nod")

    def game2():
        used_words = []

        for i in Dataset:
            chosen_key = random.choice(i)
            new = random.choice(Dataset[chosen_key])
            target = new

            # Make sure starting word isn't already used
            if target.lower() not in used_words:
                used_words.append(target.lower())
                session.say(target, expression="happy_nod")
                break

        while True:
            while True:
                session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
                _maybe_hint(target[-1].lower(), used_words)

                text = session.ask("Now your turn")
                text1 = text.lower().strip()

                # Prevent empty input
                if text1 == "":
                    session.say("Please enter a word.")
                    continue

                if text1[0] == target[-1].lower() and text1 in _NORMALIZED_DATASET.get(text1[0], []):
                    # Prevent repeated word
                    if text1 in used_words:
                        session.say("This word has already been used. Try another one.", expression="gentle_pulse")
                        continue

                    session.say("Good,Now my turn", expression="happy_nod")
                    used_words.append(text1)
                    break

                else:
                    session.say("Seems to be incorrect,could you try once more", expression="gentle_pulse")

            # AURA's turn
            available_words = [
                x for x in Dataset.get(text1[-1], [])
                if x.lower() not in used_words
            ]

            if len(available_words) == 0:
                session.say("I don't have another word for this.", expression="curious_tilt")
                session.say("You win!", expression="celebrate")
                return

            session.react("thinking_tilt")
            new = random.choice(available_words)
            target = new
            used_words.append(target.lower())

            session.say(target, expression="happy_nod")

    try:
        text = session.ask("Should I start or will you start").lower().strip()

        target = "a"

        if "i" in text:
            game1(target)

        elif "u" in text or "you" in text:
            game2()

        else:
            session.say("Please say either I or you.", expression="curious_tilt")

        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    word_chain()