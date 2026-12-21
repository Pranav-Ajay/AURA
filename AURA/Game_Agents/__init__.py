# AURA Game Agents Package
try:
    from .i_spy import i_spy
except Exception:
    def i_spy(**kwargs):
        speak = kwargs.get("speak_fn") or print
        speak("I Spy requires camera and ultralytics/cv2 dependencies.")
        return {"action": "stop", "reason": "vision_dependency_missing"}

from .would_you_rather import would_you_rather
from .story_game import story_game
from .alphabet_game import alphabet_game
from .name_place_animal_thing import name_place_animal_thing
from .word_chain import word_chain
from .count_backwards import count_backwards
from .higher_or_lower import higher_or_lower
from .number_detective import Number_detective
from .memory_game import memory_game

__all__ = [
    "i_spy",
    "would_you_rather",
    "story_game",
    "alphabet_game",
    "name_place_animal_thing",
    "word_chain",
    "count_backwards",
    "higher_or_lower",
    "Number_detective",
    "memory_game",
]
