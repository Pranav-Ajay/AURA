import random
import threading
import time
from typing import Callable, Optional


def _build_base_categories() -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    names = {
        "A": ["Aaron", "Abhay", "Abhi", "Abhinav", "Abhijith", "Abilash", "Abraham", "Adam", "Adarsh", "Adil", "Adithya", "Adithyan", "Adolf", "Adrian", "Afnan", "Agnal", "Ahmed", "Aishwarya", "Ajay", "Akarsh", "Akash", "Akhil", "Alan", "Albert", "Alec", "Alex", "Alexander", "Alisha", "Alister", "Allen", "Alvin", "Amal", "Amanda", "Amelia", "Anagha", "Anand", "Ananya", "Aniket", "Anjali", "Anna", "Annie", "Anthony", "Aram", "Arjun", "Arnold", "Aryan", "Ashwin", "Aster", "Athira", "Austin", "Avinash", "Azhar", "Aziz"],
        "B": ["Balan", "Barbara", "Bart", "Basil", "Bella", "Ben", "Benjamin", "Bernard", "Beth", "Bhagya", "Bhagyadev", "Bhavana", "Billy", "Bill", "Blake", "Bob", "Bobby", "Bonnie", "Brandon", "Brenda", "Brian", "Brianna", "Britney", "Bruce", "Bryan", "Bubbli", "Bunty"],
        "C": ["Caleb", "Calvin", "Candy", "Carl", "Carla", "Carlos", "Carmen", "Carol", "Caroline", "Catherine", "Cathy", "Cedric", "Charles", "Charlotte", "Cheryl", "Chris", "Christian", "Christina", "Christopher", "Cindy", "Claire", "Clark", "Claudia", "Cleo", "Chloe", "Colin", "Connor", "Cooper", "Craig", "Crystal"],
        "D": ["Dana", "Daniel", "Danube", "Daphne", "David", "Dean", "Deborah", "Deepak", "Deva", "Devan", "Devapriya", "Devdutt", "Devi", "Dhanvin", "Dheeraj", "Diana", "Diesel", "Dilip", "Donald", "Don", "Donny", "Dora", "Dorothy", "Douglas", "Drew", "Dylan", "Derek"],
        "E": ["Eden", "Edgar", "Edith", "Edward", "Eleanor", "Elena", "Eli", "Elijah", "Elisa", "Elisha", "Elizabeth", "Ella", "Ellen", "Ellie", "Elsa", "Emily", "Emma", "Enoch", "Eric", "Erica", "Erik", "Erin", "Ester", "Ethan", "Eugene", "Eva", "Evelyn"],
        "F": ["Fadi", "Fahad", "Faizan", "Faiyaz", "Faith", "Falak", "Farah", "Farhan", "Fatima", "Felicia", "Felix", "Fiona", "Finn", "Fisher", "Florence", "Frances", "Francis", "Frank", "Franklin", "Freddie", "Frederick"],
        "G": ["Gabriel", "Galen", "Gandhi", "Gauri", "Gouri", "Gayatri", "Gemma", "Gene", "George", "Georgina", "Gerald", "Gina", "Girish", "Gloria", "Grace", "Graham", "Grant", "Greg", "Gregory", "Gwen"],
        "H": ["Haaland", "Habib", "Hafsa", "Hailey", "Haley", "Hanif", "Hanuman", "Hanumankind", "Haniya", "Harold", "Harper", "Harry", "Hasan", "Hatim", "Heather", "Helen", "Henry", "Hendricks", "Hina", "Holly", "Howard", "Hudson", "Hugo"],
        "I": ["Ian", "Ibrahim", "Idris", "Ila", "Iliana", "Imran", "Indira", "Ines", "Ingrid", "Ira", "Irene", "Irfan", "Irina", "Isaac", "Isabella", "Isabelle", "Isha", "Ishaan", "Ishita", "Ishowspeed", "Ismail", "Ivan", "Ivana", "Ivy", "Izzy"],
        "J": ["Jack", "Jackson", "Jacob", "Jade", "Jake", "James", "Jamie", "Jane", "Janet", "Jared", "Jason", "Jasmine", "Javier", "Jay", "Jayden", "Jean", "Jeff", "Jeffrey", "Jennifer", "Jeremy", "Jerry", "Jessica", "Jill", "Joan", "Joe", "Joel", "John", "Johnny", "Jonah", "Jonathan", "Jordan", "Joseph", "Joshua", "Joy", "Judith", "Julia", "Julian", "Julie", "Justin"],
        "K": ["Kabir", "Kailash", "Kajal", "Kaleb", "Karan", "Karen", "Karim", "Karl", "Karthik", "Karthika", "Kate", "Katherine", "Kathryn", "Kavya", "Kayla", "Keith", "Kelly", "Ken", "Kenneth", "Kevin", "Kiara", "Kim", "Kimberly", "Kiran", "Kishore", "Krishna", "Krish", "Kunal", "Kurt", "Kyle"],
        "L": ["Laila", "Lakshmi", "Lara", "Larry", "Laura", "Lauren", "Leah", "Leo", "Leon", "Leonard", "Leroy", "Leslie", "Liam", "Lilly", "Lily", "Linda", "Lindsay", "Lisa", "Logan", "Loki", "Lora", "Loren", "Louis", "Lucas", "Lucy", "Luke", "Luna", "Lydia", "Lynette"],
        "M": ["Mabel", "Madhav", "Madhu", "Madison", "Mahesh", "Malik", "Manoj", "Manu", "Marc", "Marcus", "Maria", "Marie", "Marina", "Mark", "Martha", "Martin", "Mary", "Mason", "Matthew", "Maya", "Meera", "Melissa", "Michael", "Michelle", "Milan", "Mira", "Mohammed", "Mohit", "Monica", "Morgan", "Muhammed", "Murali"],
        "N": ["Nancy", "Naomi", "Nathan", "Nathaniel", "Navin", "Neil", "Neha", "Nelson", "Nia", "Nicholas", "Nick", "Nicole", "Nikhil", "Nina", "Niranjan", "Nisha", "Noah", "Nolan", "Nora", "Norman"],
        "O": ["Oakley", "Obed", "Olga", "Olive", "Olivia", "Oliver", "Omar", "Opal", "Ophelia", "Orlando", "Oscar", "Owen"],
        "P": ["Pablo", "Padma", "Palak", "Pamela", "Parth", "Patricia", "Patrick", "Paul", "Paula", "Pavithra", "Peter", "Philip", "Phoebe", "Pooja", "Prabhu", "Pranav", "Prasad", "Praveen", "Priya", "Prince"],
        "Q": ["Qadir", "Qasim", "Queen", "Queenie", "Quentin", "Quincy", "Quinn", "Qurat", "Qudrat"],
        "R": ["Rachel", "Rahul", "Raj", "Rajesh", "Rakesh", "Ralph", "Ram", "Ramesh", "Ramya", "Ranjith", "Rashid", "Ravi", "Ray", "Raymond", "Rebecca", "Reena", "Regina", "Rehan", "Rekha", "Ria", "Richard", "Ricky", "Rita", "Robert", "Robin", "Roger", "Rohan", "Rohit", "Ron", "Ronald", "Rose", "Rowan", "Roy", "Ruby", "Ryan"],
        "S": ["Sabrina", "Sachin", "Sagar", "Sahil", "Salman", "Sam", "Samantha", "Samuel", "Sandra", "Sanjay", "Sarah", "Sasha", "Scott", "Sean", "Sebastian", "Selena", "Serena", "Shane", "Sharon", "Shawn", "Sheela", "Shelby", "Shreya", "Siddharth", "Simon", "Sofia", "Sophia", "Sophie", "Stanley", "Stephen", "Steve", "Steven", "Susan", "Swathi", "Syed"],
        "T": ["Tabitha", "Tania", "Tanmay", "Tarun", "Taylor", "Ted", "Teresa", "Terry", "Theo", "Theodore", "Thomas", "Tia", "Tiffany", "Tim", "Timothy", "Tina", "Toby", "Tom", "Tommy", "Tony", "Tracy", "Trevor", "Trisha", "Tyler"],
        "U": ["Uday", "Udit", "Umar", "Uma", "Umesh", "Umair", "Urmila", "Usha", "Usman"],
        "V": ["Valentina", "Valerie", "Vanessa", "Varun", "Vasudev", "Ved", "Veena", "Velma", "Venkat", "Veronica", "Vicky", "Victor", "Victoria", "Vidya", "Vignesh", "Vijay", "Vinay", "Vincent", "Vineeth", "Vinod", "Violet", "Vishal", "Vishnu", "Vivian"],
        "W": ["Wade", "Walter", "Wanda", "Warren", "Wayne", "Wendy", "Wesley", "Whitney", "Will", "William", "Willow", "Wilson", "Winston", "Wyatt"],
        "X": ["Xander", "Xavier", "Xena", "Xenia", "Ximena", "Xiomara", "Xyla"],
        "Y": ["Yara", "Yash", "Yashika", "Yasmine", "Yasmin", "Yohan", "Yosef", "Yuvraj", "Yusuf", "Yvonne"],
        "Z": ["Zach", "Zachary", "Zaid", "Zain", "Zaina", "Zak", "Zara", "Zayd", "Zayn", "Zaynab", "Zeke", "Zia", "Zidan", "Zoe", "Zoey", "Zubair"],
    }

    places = {
        "A": ["Afghanistan", "Albania", "Algeria", "Andorra", "Angola", "Antigua and Barbuda", "Argentina", "Armenia", "Australia", "Austria", "Azerbaijan"],
        "B": ["Bahamas", "Bahrain", "Bangladesh", "Barbados", "Belarus", "Belgium", "Belize", "Benin", "Bhutan", "Bolivia", "Bosnia and Herzegovina", "Botswana", "Brazil", "Brunei", "Bulgaria", "Burkina Faso", "Burundi"],
        "C": ["Cabo Verde", "Cambodia", "Cameroon", "Canada", "Central African Republic", "Chad", "Chile", "China", "Colombia", "Comoros", "Congo", "Costa Rica", "Côte d'Ivoire", "Croatia", "Cuba", "Cyprus", "Czechia"],
        "D": ["Democratic Republic of the Congo", "Denmark", "Djibouti", "Dominica", "Dominican Republic"],
        "E": ["Ecuador", "Egypt", "El Salvador", "Equatorial Guinea", "Eritrea", "Estonia", "Eswatini", "Ethiopia"],
        "F": ["Fiji", "Finland", "France"],
        "G": ["Gabon", "Gambia", "Georgia", "Germany", "Ghana", "Greece", "Grenada", "Guatemala", "Guinea", "Guinea-Bissau", "Guyana"],
        "H": ["Haiti", "Holy See (Vatican City)", "Honduras", "Hungary"],
        "I": ["Iceland", "India", "Indonesia", "Iran", "Iraq", "Ireland", "Israel", "Italy"],
        "J": ["Jamaica", "Japan", "Jordan"],
        "K": ["Kazakhstan", "Kenya", "Kiribati", "Kuwait", "Kyrgyzstan"],
        "L": ["Laos", "Latvia", "Lebanon", "Lesotho", "Liberia", "Libya", "Liechtenstein", "Lithuania", "Luxembourg"],
        "M": ["Madagascar", "Malawi", "Malaysia", "Maldives", "Mali", "Malta", "Marshall Islands", "Mauritania", "Mauritius", "Mexico", "Micronesia", "Moldova", "Monaco", "Mongolia", "Montenegro", "Morocco", "Mozambique", "Myanmar"],
        "N": ["Namibia", "Nauru", "Nepal", "Netherlands", "New Zealand", "Nicaragua", "Niger", "Nigeria", "North Korea", "North Macedonia", "Norway"],
        "O": ["Oman"],
        "P": ["Pakistan", "Palau", "Palestine", "Panama", "Papua New Guinea", "Paraguay", "Peru", "Philippines", "Poland", "Portugal"],
        "Q": ["Qatar"],
        "R": ["Romania", "Russia", "Rwanda"],
        "S": ["Saint Kitts and Nevis", "Saint Lucia", "Saint Vincent and the Grenadines", "Samoa", "San Marino", "Sao Tome and Principe", "Saudi Arabia", "Senegal", "Serbia", "Seychelles", "Sierra Leone", "Singapore", "Slovakia", "Slovenia", "Solomon Islands", "Somalia", "South Africa", "South Korea", "South Sudan", "Spain", "Sri Lanka", "Sudan", "Suriname", "Sweden", "Switzerland", "Syria"],
        "T": ["Tajikistan", "Tanzania", "Thailand", "Timor-Leste", "Togo", "Tonga", "Trinidad and Tobago", "Tunisia", "Turkey", "Turkmenistan", "Tuvalu"],
        "U": ["Uganda", "Ukraine", "United Arab Emirates", "United Kingdom", "United States", "Uruguay", "Uzbekistan"],
        "V": ["Vanuatu", "Venezuela", "Vietnam"],
        "Y": ["Yemen"],
        "Z": ["Zambia", "Zimbabwe"],
        "W": [], "X": [],
    }

    animals = {
        "A": ["aardvark", "albatross", "alligator", "alpaca", "anaconda", "anchovy", "angelfish", "ant", "anteater", "antelope", "ape", "armadillo"],
        "B": ["baboon", "badger", "barracuda", "bat", "bear", "beaver", "bee", "beetle", "bison", "blackbird", "boar", "buffalo", "butterfly"],
        "C": ["camel", "canary", "capybara", "caribou", "cassowary", "cat", "caterpillar", "cattle", "centipede", "chameleon", "cheetah", "chicken", "chimpanzee", "chinchilla", "cobra", "cockroach", "cod", "cougar", "cow", "coyote", "crab", "crane", "crocodile", "crow"],
        "D": ["deer", "dingo", "dinosaur", "dog", "dolphin", "donkey", "dove", "dragonfly", "duck"],
        "E": ["eagle", "earthworm", "eel", "elephant", "elk", "emu"],
        "F": ["falcon", "ferret", "finch", "fish", "flamingo", "fly", "fox", "frog"],
        "G": ["gazelle", "gecko", "gerbil", "giraffe", "goat", "goose", "gorilla", "grasshopper"],
        "H": ["hamster", "hare", "hawk", "hedgehog", "hen", "hippopotamus", "hornet", "horse", "hummingbird", "hyena"],
        "I": ["ibis", "iguana"],
        "J": ["jackal", "jaguar", "jellyfish"],
        "K": ["kangaroo", "kingfisher", "koala", "komodo dragon"],
        "L": ["ladybug", "lemur", "leopard", "lion", "lizard", "llama", "lobster", "lynx"],
        "M": ["macaw", "magpie", "manatee", "mandrill", "manta ray", "marten", "meerkat", "mink", "mole", "monkey", "moose", "mosquito", "moth", "mouse", "mule"],
        "N": ["narwhal", "newt", "nightingale"],
        "O": ["octopus", "opossum", "orangutan", "orca", "ostrich", "otter", "owl", "ox", "oyster"],
        "P": ["panda", "panther", "parrot", "peacock", "pelican", "penguin", "pheasant", "pig", "pigeon", "platypus", "polar bear", "pony", "porcupine", "porpoise", "prairie dog", "puma", "python"],
        "Q": ["quail"],
        "R": ["rabbit", "raccoon", "ram", "rat", "raven", "reindeer", "rhinoceros", "robin", "rooster"],
        "S": ["salamander", "salmon", "scorpion", "seahorse", "seal", "shark", "sheep", "shrimp", "skunk", "sloth", "snail", "snake", "sparrow", "spider", "squid", "squirrel", "starfish", "stingray", "stork", "swan"],
        "T": ["tapir", "tarantula", "termite", "tiger", "toad", "toucan", "turkey", "turtle"],
        "V": ["vulture"],
        "W": ["walrus", "wasp", "weasel", "whale", "wolf", "wolverine", "wombat", "woodpecker", "worm"],
        "Y": ["yak", "yeti"],
        "Z": ["zebra"],
        "U": [], "X": [],
    }

    things = {
        "A": ["Apple", "Apricot", "Anchor", "Arrow", "Axe", "Armchair", "Alarm Clock", "Airplane", "Album", "Apron", "Asphalt", "App", "Avocado", "Accordion", "Aquarium"],
        "B": ["Ball", "Bat", "Basket", "Bottle", "Book", "Bag", "Bucket", "Blanket", "Bell", "Bread", "Brush", "Bulb", "Butter", "Bench", "Bicycle"],
        "C": ["Car", "Cat", "Camera", "Cup", "Chair", "Clock", "Computer", "Coin", "Candle", "Cabinet", "Cake", "Cap", "Curtain", "Cushion", "Cable"],
        "D": ["Desk", "Door", "Drum", "Doll", "Diamond", "Dice", "Dish", "Drawer", "Drone", "Dustbin", "Duck", "Diary", "Drill", "Dress"],
        "E": ["Egg", "Engine", "Envelope", "Eraser", "Earphones", "Elevator", "Extension Cord", "Easel", "Earrings", "Eggplant", "Electric Fan"],
        "F": ["Fan", "Fork", "Flower", "Flag", "Frame", "Fire", "Fence", "Football", "Fridge", "Freezer", "File", "Flashlight", "Faucet", "Feather", "Flute"],
        "G": ["Glass", "Gate", "Glove", "Guitar", "Gift", "Garden", "Garbage Bin", "Glue", "Glasses", "Game", "Gold", "Generator", "Grill"],
        "H": ["Hammer", "Hat", "Helmet", "House", "Hanger", "Handbag", "Headphones", "Honey", "Hose", "Hoodie", "Hook", "Harp"],
        "I": ["Ice", "Ice Cream", "Ink", "Iron", "Ink Pen", "ID Card", "Igloo", "Ice Cube", "Inhaler"],
        "J": ["Jar", "Jacket", "Jeans", "Juicer", "Jug", "Jet", "Jigsaw", "Jewellery", "Joystick"],
        "K": ["Key", "Keyboard", "Knife", "Kettle", "Kite", "Kiwi", "Knapsack", "Kayak", "Kitchen"],
        "L": ["Lamp", "Laptop", "Leaf", "Lock", "Ladder", "Lantern", "Lemon", "Luggage", "Lens", "Log"],
        "M": ["Mouse", "Mirror", "Mug", "Mat", "Magazine", "Microphone", "Monitor", "Motorcycle", "Map", "Mask", "Medicine", "Magnet"],
        "N": ["Needle", "Notebook", "Net", "Napkin", "Necklace", "Newspaper", "Nail", "Nut", "Noodles"],
        "O": ["Orange", "Oven", "Oil", "Onion", "Oar", "Ornament", "Office Chair", "Octopus Toy", "Omelette"],
        "P": ["Pen", "Pencil", "Phone", "Plate", "Pillow", "Paper", "Pot", "Pan", "Paint", "Printer", "Pizza", "Pumpkin", "Puzzle", "Pocket"],
        "Q": ["Quilt", "Queen Bed", "Quiver", "Quartz", "Question Paper", "Quiche"],
        "R": ["Radio", "Rope", "Ring", "Ruler", "Rocket", "Refrigerator", "Rug", "Remote", "Rose", "Robot"],
        "S": ["Spoon", "Sofa", "Shoe", "Shirt", "Soap", "Scissors", "Screen", "Stone", "Stick", "Stapler", "Shelf", "Switch", "Screwdriver"],
        "T": ["Table", "Television", "Toothbrush", "Toothpaste", "Toy", "Towel", "Truck", "Train", "Tent", "Thermos", "Tie", "Tablet"],
        "U": ["Umbrella", "Uniform", "USB Drive", "Utensil", "Urn", "Utility Knife", "Ukulele"],
        "V": ["Vacuum", "Vent", "Vest", "Veil", "Vase", "Vehicle", "Violin", "Video Camera", "Van", "Vegetable", "Volleyball"],
        "W": ["Washing Machine", "Water", "Wax", "Wall", "Well", "Wallet", "Watch", "Window", "Wheel", "Whistle", "Wire", "Wood"],
        "X": ["Xylophone", "X-ray", "Xbox", "Xerox Machine"],
        "Y": ["Yacht", "Yogurt", "Yarn", "Yo-yo", "Yolk"],
        "Z": ["Zip", "Zipper", "Zucchini", "Zero", "Zombie", "Zoo", "Zebra Toy", "Zinc", "Zeppelin"],
    }

    return names, places, animals, things


Names, place, Animal, Things = _build_base_categories()
Alphabets = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", "V", "W", "X", "Y", "Z"]

for cat in (Names, place, Animal, Things):
    for ltr in cat:
        cat[ltr] = [w.lower() for w in cat[ltr]]


def load_enriched_categories() -> tuple[dict[str, list[str]], dict[str, list[str]], dict[str, list[str]], dict[str, list[str]]]:
    """
    Enriches `Names`, `place`, `Animal`, and `Things` with words from NLTK's `words`
    corpus (auto-downloading if needed), falling back safely to the built-in sets.
    """
    enriched_names = {k: list(v) for k, v in Names.items()}
    enriched_places = {k: list(v) for k, v in place.items()}
    enriched_animals = {k: list(v) for k, v in Animal.items()}
    enriched_things = {k: list(v) for k, v in Things.items()}

    try:
        import nltk
        from nltk.corpus import words as nltk_words

        try:
            corpus = nltk_words.words()
        except LookupError:
            nltk.download("words", quiet=True)
            corpus = nltk_words.words()

        for raw_w in corpus:
            w = raw_w.strip().lower()
            if not w or not w.isalpha() or len(w) < 2 or len(w) > 15:
                continue
            first_upper = w[0].upper()
            if first_upper not in enriched_things:
                continue

            if w not in enriched_things[first_upper]:
                enriched_things[first_upper].append(w)
            if raw_w[:1].isupper() and w not in enriched_names[first_upper]:
                enriched_names[first_upper].append(w)
            if raw_w[:1].isupper() and w not in enriched_places[first_upper]:
                enriched_places[first_upper].append(w)
            if w not in enriched_animals[first_upper]:
                enriched_animals[first_upper].append(w)
    except Exception:
        pass

    return enriched_names, enriched_places, enriched_animals, enriched_things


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


def name_place_animal_thing(
    stress_level: str = "high",
    get_current_stress_fn: Optional[Callable[[], str]] = None,
    speak_fn: Optional[Callable[[str], None]] = None,
    listen_fn: Optional[Callable[[], str]] = None,
    expression_fn: Optional[Callable[[str], None]] = None,
    hardware_interrupt_fn: Optional[Callable[[], Optional[str]]] = None,
    adapt_interval_sec: float = 90.0,
) -> dict:
    session = RobotGameSession(
        game_name="Name Place Animal Thing",
        stress_level=stress_level,
        get_current_stress_fn=get_current_stress_fn,
        speak_fn=speak_fn,
        listen_fn=listen_fn,
        expression_fn=expression_fn,
        hardware_interrupt_fn=hardware_interrupt_fn,
        adapt_interval_sec=adapt_interval_sec,
    )

    names_map, places_map, animals_map, things_map = load_enriched_categories()
    hint_state = {"extra_hints": False}
    letter = "A"
    stop_cycle = threading.Event()

    def _reduce_difficulty():
        hint_state["extra_hints"] = True
        return "I'll share a friendly hint for each category so you don't have to overthink."

    def thread():
        nonlocal letter
        while not stop_cycle.is_set():
            for i in Alphabets:
                if stop_cycle.is_set():
                    break
                letter = i
                stop_cycle.wait(1)

    t = threading.Thread(target=thread, daemon=True)
    t.start()

    def game(a):
        a = a.upper()
        if a in names_map and names_map[a]:
            session.say(f"Name suggestion: {random.choice(names_map[a])}", expression="curious_tilt")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["extra_hints"] and names_map.get(a):
                session.say(f"Hint—try something like '{names_map[a][0]}'")
            text1 = session.ask("Enter a Name: ").strip().lower()
            if text1 in names_map.get(a, []):
                session.say("Good, now place", expression="happy_nod")
                break
            session.say("I don't think such a word exists, could you please suggest another word", expression="gentle_pulse")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["extra_hints"] and places_map.get(a):
                session.say(f"Hint—try something like '{places_map[a][0]}'")
            text2 = session.ask("Enter a Place: ").strip().lower()
            if text2 in places_map.get(a, []):
                session.say("Good, now animal", expression="happy_nod")
                break
            session.say("I don't think such a word exists, could you please suggest another word", expression="gentle_pulse")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["extra_hints"] and animals_map.get(a):
                session.say(f"Hint—try something like '{animals_map[a][0]}'")
            text3 = session.ask("Enter an Animal: ").strip().lower()
            if text3 in animals_map.get(a, []):
                session.say("Good, now thing", expression="happy_nod")
                break
            session.say("I don't think such a word exists, could you please suggest another word", expression="gentle_pulse")

        while True:
            session.check_stress_adaptation(on_reduce_difficulty=_reduce_difficulty)
            if hint_state["extra_hints"] and things_map.get(a):
                session.say(f"Hint—try something like '{things_map[a][0]}'")
            text4 = session.ask("Enter a Thing: ").strip().lower()
            if text4 in things_map.get(a, []):
                session.say("Good job!", expression="celebrate")
                break
            session.say("I don't think such a word exists, could you please suggest another word", expression="gentle_pulse")

    def guess_alpha():
        input1 = session.ask("Should I start or do you want to start? ").strip().lower()
        if "you" in input1 or "u" in input1:
            session.say("Ok, please type 'start'", expression="curious_tilt")
            if session.ask().strip().lower() == "start":
                j = letter
                session.say(f"Selected letter: {j}", expression="happy_nod")
                game(j)
        else:
            session.react("thinking_tilt")
            time.sleep(random.randint(2, 4))
            j = random.choice(Alphabets)
            session.say(f"Chosen letter by me: {j}", expression="happy_nod")
            game(j)

    try:
        guess_alpha()
        return {"action": "completed"}
    except GameControlInterrupt as ctrl:
        return ctrl.result
    finally:
        stop_cycle.set()


if __name__ == "__main__":
    name_place_animal_thing()