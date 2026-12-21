import random
import threading
import time
from typing import Callable, Optional

ODD_LETTERS = ["A", "C", "E", "G", "I", "K", "M", "O", "Q", "S", "U", "W", "Y"]
EVEN_LETTERS = ["B", "D", "F", "H", "J", "L", "N", "P", "R", "T", "V", "X", "Z"]

food1 = {
    "A": [
        "Apple", "Apple pie", "Apple juice", "Appam", "Ada",
        "Aloo paratha", "Appam and motta curry", "Avocado", "Apricot", "Asparagus"
    ],
    "C": [
        "Cashew", "Cheese", "Cheese roast", "Chutney",
        "Chicken tikka masala", "Chowmein", "Chicken", "Curry",
        "Calamari", "Coconut", "Chocolate", "Corn", "Carrot", "Cake"
    ],
    "E": [
        "Egg", "Egg curry", "Egg fried rice", "Egg roll",
        "Eclair", "Edamame", "English muffin", "Enchilada"
    ],
    "G": [
        "Grapes", "Guava", "Garlic bread", "Ghee roast",
        "Gulab jamun", "Granola", "Gnocchi", "Gingerbread"
    ],
    "I": [
        "Ice cream", "Idli", "Indian curry", "Ice pops",
        "Italian pasta", "Indian bread"
    ],
    "K": [
        "Kiwi", "Kebab", "Khichdi", "Kheer",
        "Kimchi", "Kulfi", "Kofta", "Kale"
    ],
    "M": [
        "Mango", "Mango pickle", "Masala dosa", "Milkshake",
        "Momos", "Mushroom", "Macaroni", "Muffin"
    ],
    "O": [
        "Orange", "Oats", "Omelette", "Onion rings",
        "Olives", "Okra", "Oreo"
    ],
    "Q": [
        "Quiche", "Quinoa", "Quesadilla", "Quail egg"
    ],
    "S": [
        "Sandwich", "Samosa", "Soup", "Salad",
        "Sushi", "Spaghetti", "Strawberry", "Spinach"
    ],
    "U": [
        "Udon", "Uttapam", "Upma", "Ugli fruit"
    ],
    "W": [
        "Watermelon", "Waffle", "Walnut", "Wrap",
        "White sauce pasta", "Wasabi", "Wine"
    ],
    "Y": [
        "Yogurt", "Yellow rice", "Yam", "Yakitori",
        "Yorkshire pudding"
    ],
    "hjj": []
}

food2 = {
    "B": [
        "Butter chicken", "Bhel puri", "Butter roast", "Butter masala dosa",
        "Badam", "Burger", "Blueberry", "Blueberries", "Biscuit",
        "Bonda", "Broccoli", "Banana", "Bread", "Brownie"
    ],
    "D": [
        "Dumpling", "Doughnut", "Dim sum", "Dal makhani",
        "Dal", "Dosa", "Dhokla", "Dates", "Dragon fruit", "Duck curry"
    ],
    "F": [
        "Fish", "Fish curry", "French fries", "Fried rice",
        "Falafel", "Focaccia", "Fruit salad", "Fudge"
    ],
    "H": [
        "Hamburger", "Hot dog", "Honey", "Hummus",
        "Hash brown", "Halwa", "Hazelnut", "Hot chocolate"
    ],
    "J": [
        "Jalebi", "Jam", "Jelly", "Jackfruit",
        "Jambalaya", "Jujube", "Jujube fruit"
    ],
    "L": [
        "Ladoo", "Lasagna", "Lemon rice", "Lime",
        "Lentil soup", "Lollipop chicken", "Lychee"
    ],
    "N": [
        "Noodles", "Nachos", "Naan", "Nutella",
        "Nuggets", "Nut", "Nasi goreng"
    ],
    "P": [
        "Pizza", "Pasta", "Paneer butter masala", "Pani puri",
        "Pancake", "Papaya", "Popcorn", "Pumpkin"
    ],
    "R": [
        "Rice", "Rasam", "Roti", "Rajma",
        "Ramen", "Rasgulla", "Red velvet cake", "Radish"
    ],
    "T": [
        "Tea", "Tomato soup", "Tandoori chicken", "Tacos",
        "Toast", "Tofu", "Turkey", "Tiramisu"
    ],
    "V": [
        "Vanilla ice cream", "Vegetable biryani", "Veg fried rice",
        "Vada", "Veg noodles", "Venison"
    ],
    "X": [
        "Xacuti", "Xiao long bao", "Xigua"
    ],
    "Z": [
        "Zucchini", "Ziti", "Zinger burger",
        "Zarda", "Zucchini bread"
    ],
    "ffg": []
}

sports1_fallback = {
    "A": ["Archery", "Athletics", "Aerobics"],
    "C": ["Cricket", "Cycling", "Chess", "Canoeing"],
    "E": ["Equestrian", "Esports"],
    "G": ["Golf", "Gymnastics"],
    "I": ["Ice hockey", "Ice skating"],
    "K": ["Kabaddi", "Karate", "Kayaking", "Kickboxing"],
    "M": ["Marathon", "Martial arts"],
    "O": ["Obstacle racing", "Orienteering"],
    "Q": ["Quidditch"],
    "S": ["Soccer", "Swimming", "Skateboarding", "Surfing"],
    "U": ["Ultimate frisbee"],
    "W": ["Wrestling", "Weightlifting", "Water polo"],
    "Y": ["Yoga", "Yachting"],
}

sports2_fallback = {
    "B": ["Badminton", "Basketball", "Baseball", "Boxing"],
    "D": ["Diving", "Discus throw", "Darts"],
    "F": ["Football", "Fencing", "Figure skating"],
    "H": ["Hockey", "Handball", "High jump"],
    "J": ["Judo", "Javelin throw", "Jogging"],
    "L": ["Long jump", "Lacrosse"],
    "N": ["Netball"],
    "P": ["Polo", "Powerlifting", "Paragliding"],
    "R": ["Running", "Rugby", "Rowing"],
    "T": ["Tennis", "Table tennis", "Taekwondo", "Triathlon"],
    "V": ["Volleyball", "Vault"],
    "X": ["X-games"],
    "Z": ["Zumba"],
}

SEMANTIC_TOPIC_LEXNAMES: dict[str, set[str]] = {
    "food": {"noun.food"},
    "animals": {"noun.animal"},
    "animal": {"noun.animal"},
    "places": {"noun.location"},
    "place": {"noun.location"},
    "travel": {"noun.location"},
    "things": {"noun.artifact", "noun.object"},
    "thing": {"noun.artifact", "noun.object"},
    "sports": {"noun.act"},
    "sport": {"noun.act"},
    "nature": {"noun.plant", "noun.phenomenon", "noun.substance"},
    "people": {"noun.person"},
}


def build_semantic_topic_banks() -> dict[str, tuple[dict[str, list[str]], dict[str, list[str]]]]:
    """
    Uses NLTK WordNet semantic segmentation (`synset.lexname()`) to group English nouns
    into categories (food, animals, places/travel, things, sports/activities, nature, people)
    and splits them into odd-letter (A, C, E...) and even-letter (B, D, F...) banks.
    """
    banks: dict[str, tuple[dict[str, list[str]], dict[str, list[str]]]] = {
        "food": (
            {k: list(v) for k, v in food1.items()},
            {k: list(v) for k, v in food2.items()},
        ),
        "sports": (
            {k: list(v) for k, v in sports1_fallback.items()},
            {k: list(v) for k, v in sports2_fallback.items()},
        ),
    }

    for topic_key in ("animals", "places", "things", "nature", "people"):
        banks[topic_key] = (
            {ltr: [] for ltr in ODD_LETTERS},
            {ltr: [] for ltr in EVEN_LETTERS},
        )

    try:
        import nltk
        from nltk.corpus import wordnet as wn

        try:
            synsets = list(wn.all_synsets("n"))
        except LookupError:
            nltk.download("wordnet", quiet=True)
            synsets = list(wn.all_synsets("n"))

        lex_to_topics: dict[str, list[str]] = {}
        for topic_name, lex_set in SEMANTIC_TOPIC_LEXNAMES.items():
            canonical = {
                "animal": "animals",
                "place": "places",
                "travel": "places",
                "thing": "things",
                "sport": "sports",
            }.get(topic_name, topic_name)
            for lx in lex_set:
                lex_to_topics.setdefault(lx, [])
                if canonical not in lex_to_topics[lx]:
                    lex_to_topics[lx].append(canonical)

        seen_per_topic: dict[str, set[str]] = {
            t: {w.lower() for d in banks[t] for words in d.values() for w in words}
            for t in banks
        }

        for syn in synsets:
            matched_topics = lex_to_topics.get(syn.lexname())
            if not matched_topics:
                continue

            for lemma in syn.lemmas():
                raw_name = lemma.name().replace("_", " ").strip()
                if not raw_name or len(raw_name) < 2 or len(raw_name) > 22:
                    continue
                if not all(ch.isalpha() or ch == " " for ch in raw_name):
                    continue

                formatted = raw_name.capitalize()
                first_ltr = formatted[0].upper()
                lower_key = formatted.lower()

                for topic in matched_topics:
                    if lower_key in seen_per_topic[topic]:
                        continue
                    odd_bank, even_bank = banks[topic]
                    if first_ltr in odd_bank:
                        odd_bank[first_ltr].append(formatted)
                        seen_per_topic[topic].add(lower_key)
                    elif first_ltr in even_bank:
                        even_bank[first_ltr].append(formatted)
                        seen_per_topic[topic].add(lower_key)
    except Exception:
        pass

    # Aliases so user input like "travel", "place", "animal", "thing", "sport" all resolve
    banks["travel"] = banks["places"]
    banks["place"] = banks["places"]
    banks["animal"] = banks["animals"]
    banks["thing"] = banks["things"]
    banks["sport"] = banks["sports"]
    return banks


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


def alphabet_game(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Alphabet Game",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    topic_banks = build_semantic_topic_banks()
    hint_state = {"show_hints": False}
    active_bank1 = food1
    active_bank2 = food2
    topic_label = "food"

    def _reduce_difficulty():
        hint_state["show_hints"] = True
        return "I'll share a quick example hint for each letter so you can relax and enjoy."

    def checking1(text1, i):
        while True:
            text1 = text1.strip().capitalize()

            # Prevent empty input
            if text1 == "":
                text1 = session.ask(f"Please enter a {topic_label}: ")
                continue

            if text1 in active_bank1[i]:
                session.say("Now my turn", expression="happy_nod")
                return text1
            else:
                text1 = session.ask(
                    "I don't think such a word exists, could you try once more?"
                )

    def checking2(text2, j):
        while True:
            text2 = text2.strip().capitalize()

            # Prevent empty input
            if text2 == "":
                text2 = session.ask(f"Please enter a {topic_label}: ")
                continue

            if text2 in active_bank2[j]:
                session.say("Now my turn", expression="happy_nod")
                return text2
            else:
                text2 = session.ask(
                    "I don't think such a word exists, could you try once more?"
                )

    def game1():
        session.say("OK start", expression="happy_bounce")

        for i, j in zip(active_bank1, active_bank2):
            # Skip empty categories
            if len(active_bank1[i]) == 0 or len(active_bank2[j]) == 0:
                continue

            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["show_hints"]:
                session.say(f"Letter '{i}' hint: {random.choice(active_bank1[i])}", expression="curious_tilt")

            text = session.ask(f"Your turn (Letter {i}): ")
            text1 = checking1(text, i)

            session.react("thinking_tilt")
            session.say(random.choice(active_bank2[j]))
            session.say("Now your turn")

    def game2():
        session.say("OK start", expression="happy_bounce")

        for i, j in zip(active_bank1, active_bank2):
            # Skip empty categories
            if len(active_bank1[i]) == 0 or len(active_bank2[j]) == 0:
                continue

            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            session.react("thinking_tilt")
            session.say(random.choice(active_bank1[i]))
            session.say("Now your turn")

            if hint_state["show_hints"]:
                session.say(f"Letter '{j}' hint: {random.choice(active_bank2[j])}", expression="curious_tilt")

            text = session.ask(f"Your turn (Letter {j}): ")
            text2 = checking2(text, j)

    try:
        session.say(
            "What is your favourite topic? (food, animals, places, travel, things, sports, nature, or people)",
            expression="curious_tilt",
        )
        text = session.ask().strip().lower()

        if text in topic_banks:
            active_bank1, active_bank2 = topic_banks[text]
            topic_label = text

            session.say("Should I start or will you start", expression="curious_tilt")
            text1 = session.ask().strip().lower()

            if text1 == "i":
                game1()
            elif text1 == "you" or text1 == "u":
                game2()
            else:
                session.say("Please enter either I or You.")
        else:
            session.say(
                "Sorry, please choose from: food, animals, places, travel, things, sports, nature, or people.",
                expression="gentle_pulse",
            )

        return {"action": "completed"}

    except GameControlInterrupt as ctrl:
        return ctrl.result


if __name__ == "__main__":
    alphabet_game()