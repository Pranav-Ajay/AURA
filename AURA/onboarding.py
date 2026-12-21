def scan1():
    print("[Privacy Mode 1] Scanning environmental data only when you explicitly ask.")


def scan2():
    print("[Privacy Mode 2] Scanning environmental data only during active conversations.")


def scan3():
    print("[Privacy Mode 3] Scanning environmental data whenever active, except in private mode.")


def scan4():
    print("[Privacy Mode 4] Continuous surrounding monitoring enabled.")


def _confirm_name(prompt_message: str) -> str:
    if prompt_message:
        print(prompt_message)

    while True:
        name = input("You: ").strip()
        if not name:
            print("AURA: Please tell me a name.")
            continue

        print(f"AURA: Wow, now that's a nice name! I would like to confirm it once more—is it {name}?")
        confirm = input("You (yes/no): ").strip().lower()

        if confirm in {"yes", "y", "yeah", "yep", "correct"} or "yes" in confirm.split():
            print(f"AURA: Nice! So from today onwards I will call you {name}.")
            return name
        elif confirm in {"no", "n", "nah", "nope"} or "no" in confirm.split():
            print("AURA: Oh, I am sorry! Could you please say your name again?")
        else:
            print("AURA: Please say yes or no so I can confirm your name.")


def _parse_privacy_option(raw: str) -> str:
    cleaned = raw.strip().lower()
    for opt in ("1", "2", "3", "4", "5"):
        if cleaned == opt or cleaned.endswith(f" {opt}") or cleaned.startswith(f"option {opt}"):
            return opt
    return ""


def run_onboarding() -> dict:
    primary_name = _confirm_name("AURA: Hello! I am AURA, your personal pet robot. May I know your name please?")
    active_name = primary_name
    pet_name = None

    while True:
        print("AURA: Do you have a pet name so that I can call you by that?")
        user_choice = input("You (yes/no): ").strip().lower()

        if user_choice in {"yes", "y", "yeah", "yep"} or "yes" in user_choice.split():
            pet_name = _confirm_name("AURA: May I know your pet name please?")
            active_name = pet_name
            break
        elif user_choice in {"no", "n", "nah", "nope"} or "no" in user_choice.split():
            print("AURA: Okay, got it!")
            break
        else:
            print("AURA: Please say yes or no.")

    print(
        "\nAURA: As per my company, I am only authorised to access data based on your requirement. "
        "Your privacy is important to me—I only use the camera and microphone for data access.\n"
        "When would you like me to access environmental data?\n"
        "  1. Only when you ask me to\n"
        "  2. Only during conversations with me\n"
        "  3. Whenever I'm active, except during private mode\n"
        "  4. Always monitor surroundings\n"
        "  5. Custom preference"
    )

    custom_pref = None
    while True:
        raw_option = input("You (choose 1-5): ").strip()
        option = _parse_privacy_option(raw_option)

        if option == "1":
            scan1()
            break
        elif option == "2":
            scan2()
            break
        elif option == "3":
            scan3()
            break
        elif option == "4":
            scan4()
            break
        elif option == "5":
            print("AURA: Okay, how would you like it?")
            custom_pref = input("You: ").strip()
            break
        else:
            print("AURA: Sorry, I didn't catch that. Please enter a number from 1 to 5.")

    return {
        "user_name": active_name,
        "primary_name": primary_name,
        "pet_name": pet_name,
        "privacy_option": option,
        "custom_privacy_preference": custom_pref,
    }


if __name__ == "__main__":
    profile = run_onboarding()
    print("Onboarding result:", profile)

# ===========================================================================
# ProfileManager CLASS FOR AURA CONVERSATION ENGINE INTEGRATION (SQLite/Django)
# ===========================================================================
import json
import sys
from pathlib import Path
from typing import Callable, Optional


def _get_aura_crud():
    here = Path(__file__).resolve().parent
    root = here.parent if (here.parent / "aura_db").exists() else here
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from aura_db import crud

    return crud


class ProfileManager:
    def __init__(
        self,
        profile_path: str = "aura_user_profile.json",
        user_id: str = "user_001",
    ):
        self.profile_path = Path(profile_path)
        self.user_id = user_id
        self._profile: dict = {}
        self._crud = None
        try:
            self._crud = _get_aura_crud()
        except Exception:
            self._crud = None

        self._load_profile()

    def _load_profile(self):
        # 1. Load from SQLite (Django `user_profile` table)
        if self._crud is not None:
            try:
                db_profile = self._crud.get_user_profile(self.user_id)
                if db_profile is not None:
                    self._profile = {
                        "user_id": db_profile.user_id,
                        "name": db_profile.name or "Friend",
                        "user_name": db_profile.name or "Friend",
                        "primary_name": db_profile.primary_name or db_profile.name or "Friend",
                        "pet_name": db_profile.pet_name,
                        "privacy_option": db_profile.privacy_option or "1",
                        "custom_privacy_preference": db_profile.custom_privacy_preference,
                        "communication_style": db_profile.communication_style or "warm and supportive",
                        "interests": self._crud.decode_list_field(
                            db_profile.interests,
                            ["general conversation", "relaxation", "music"],
                        ),
                        "calming_preferences": self._crud.decode_list_field(
                            db_profile.calming_preferences,
                            ["light games", "gentle chat"],
                        ),
                    }
                    return
            except Exception:
                pass

        # 2. One-time legacy migration if an older JSON profile exists
        if self.profile_path.exists():
            try:
                with open(self.profile_path, "r", encoding="utf-8") as f:
                    legacy = json.load(f)
                if isinstance(legacy, dict) and legacy:
                    self._profile = legacy
                    if self._crud is not None:
                        self.save_profile(legacy)
            except Exception:
                self._profile = {}

    def is_onboarded(self) -> bool:
        if self._crud is not None and not self._profile:
            self._load_profile()
        return bool(self._profile and (self._profile.get("user_name") or self._profile.get("name")))

    def get_profile(self) -> dict:
        if self._crud is not None and not self._profile:
            self._load_profile()
        name = self._profile.get("user_name") or self._profile.get("name") or "Friend"
        return {
            "user_id": self._profile.get("user_id", self.user_id),
            "name": name,
            "user_name": name,
            "primary_name": self._profile.get("primary_name", name),
            "pet_name": self._profile.get("pet_name"),
            "privacy_option": self._profile.get("privacy_option", "1"),
            "custom_privacy_preference": self._profile.get("custom_privacy_preference"),
            "communication_style": self._profile.get("communication_style", "warm and supportive"),
            "interests": self._profile.get("interests", ["general conversation", "relaxation", "music"]),
            "calming_preferences": self._profile.get("calming_preferences", ["light games", "gentle chat"]),
        }

    def save_profile(self, profile: dict):
        self._profile.update(profile)
        active_name = self._profile.get("user_name") or self._profile.get("name") or "Friend"
        self._profile["user_id"] = self.user_id
        self._profile["name"] = active_name
        self._profile["user_name"] = active_name

        if self._crud is not None:
            self._crud.upsert_user_profile(
                user_id=self.user_id,
                name=active_name,
                communication_style=self._profile.get("communication_style", "warm and supportive"),
                interests=self._profile.get("interests", ["general conversation", "relaxation", "music"]),
                calming_preferences=self._profile.get("calming_preferences", ["light games", "gentle chat"]),
                primary_name=self._profile.get("primary_name", active_name),
                pet_name=self._profile.get("pet_name"),
                privacy_option=str(self._profile.get("privacy_option", "1"))[:1],
                custom_privacy_preference=self._profile.get("custom_privacy_preference"),
            )
            return

        # Fallback only if Django DB could not be imported
        with open(self.profile_path, "w", encoding="utf-8") as f:
            json.dump(self._profile, f, indent=2)

    def run_onboarding(
        self,
        speak_fn: Optional[Callable[[str], None]] = None,
        listen_fn: Optional[Callable[[], str]] = None,
    ) -> dict:
        say = speak_fn or print
        ask = listen_fn or input

        say("AURA: Hello! I am AURA, your emotional support companion robot.")
        say("AURA: May I know your name please?")
        primary_name = ""
        while not primary_name:
            val = ask().strip()
            if val:
                primary_name = val
                say(f"AURA: Nice to meet you, {primary_name}!")

        active_name = primary_name
        say(f"AURA: Do you have a nickname or pet name so that I can call you by that? (yes/no)")
        has_pet = ask().strip().lower()
        pet_name = None
        if has_pet in {"yes", "y", "yeah", "sure"}:
            say("AURA: What nickname would you like me to use?")
            val = ask().strip()
            if val:
                pet_name = val
                active_name = pet_name
                say(f"AURA: Wonderful! From now on I will call you {active_name}.")

        say(
            "\nAURA: Privacy Settings - When would you like me to access environmental sensors (camera/mic)?\n"
            "  1. Only when you ask me to\n"
            "  2. Only during conversations with me\n"
            "  3. Whenever active (except private mode)\n"
            "  4. Always active\n"
            "  5. Custom preference"
        )
        opt = ask().strip()
        if opt not in {"1", "2", "3", "4", "5"}:
            opt = "1"

        res = {
            "name": active_name,
            "user_name": active_name,
            "primary_name": primary_name,
            "pet_name": pet_name,
            "privacy_option": opt,
            "communication_style": "warm and supportive",
            "interests": ["relaxation", "games", "daily planning"],
            "calming_preferences": ["soothing games", "mindful breathing"],
        }
        self.save_profile(res)
        return self.get_profile()
