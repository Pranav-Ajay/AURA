"""
=============================================================================
                       AURA - EMOTIONAL SUPPORT MINI ROBOT
                       Unified Master Controller & Launcher
=============================================================================
"""

import os
import sys
from pathlib import Path

# Ensure all subdirectories are in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
CONV_DIR = PROJECT_ROOT / "Conversational AI"
REMINDER_DIR = PROJECT_ROOT / "Reminder system"
GAME_DIR = PROJECT_ROOT / "Game_agents"
STRESS_DIR = PROJECT_ROOT / "Stress classification"

for p in (PROJECT_ROOT, CONV_DIR, REMINDER_DIR, GAME_DIR, STRESS_DIR):
    if p.exists() and str(p) not in sys.path:
        sys.path.insert(0, str(p))

# Ensure game_agents alias
try:
    import Game_agents
    sys.modules["game_agents"] = Game_agents
except Exception:
    pass


def print_banner():
    banner = r"""
    ╔═════════════════════════════════════════════════════════════════════════╗
    ║                                                                         ║
    ║        █████╗ ██╗   ██╗██████╗  █████╗       ██████╗  ██████╗ ████████╗ ║
    ║       ██╔══██╗██║   ██║██╔══██╗██╔══██╗      ██╔══██╗██╔═══██╗╚══██╔══╝ ║
    ║       ███████║██║   ██║██████╔╝███████║█████╗██████╔╝██║   ██║   ██║    ║
    ║       ██╔══██║██║   ██║██╔══██╗██╔══██║╚════╝██╔══██╗██║   ██║   ██║    ║
    ║       ██║  ██║╚██████╔╝██║  ██║██║  ██║      ██║  ██║╚██████╔╝   ██║    ║
    ║       ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝      ╚═╝  ╚═╝ ╚═════╝    ╚═╝    ║
    ║                                                                         ║
    ║             A U R A   E M O T I O N A L   S U P P O R T                 ║
    ║                         M I N I   R O B O T                             ║
    ╚═════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def run_full_aura():
    print("\n[LAUNCHING] AURA Unified Conversational Engine...")
    from aura_conversation_engine import AuraConversationEngine
    engine = AuraConversationEngine()
    engine.run()


def run_onboarding_menu():
    print("\n[LAUNCHING] User Onboarding & Profile Setup...")
    from onboarding import ProfileManager
    pm = ProfileManager("aura_user_profile.json")
    profile = pm.run_onboarding()
    print("\n[SUCCESS] Profile saved successfully:")
    for k, v in profile.items():
        print(f"  • {k}: {v}")


def run_reminder_menu():
    print("\n[LAUNCHING] Reminder & Scheduling Engine...")
    import Reminder_engine
    print("\n--- AURA Reminder System ---")
    print("1. List pending reminders")
    print("2. Schedule a new reminder via Natural Language")
    print("3. View / Create shopping list")
    print("4. Return to main menu")
    
    choice = input("\nSelect option (1-4): ").strip()
    if choice == "1":
        Reminder_engine.list_reminders()
    elif choice == "2":
        prompt = input("Enter your reminder request (e.g. 'remind me to drink water at 4pm'): ")
        handled, res = Reminder_engine.handle_reminder_or_list_command(prompt)
        print("Result:", res)
    elif choice == "3":
        Reminder_engine.create_list("shopping")
    else:
        print("Returning...")


def run_stress_menu():
    print("\n[LAUNCHING] Stress & Emotion Classification...")
    try:
        import emotion_classifier
        print("1. Run live camera emotion detection (requires OpenCV & TensorFlow)")
        print("2. Test thread-safe EmotionMonitor state simulation")
        c = input("Choose (1/2): ").strip()
        if c == "1":
            emotion_classifier.run_emotion_classification()
        else:
            mon = emotion_classifier.EmotionMonitor()
            print("Simulating emotion updates:")
            for emo, conf, streak, stress in [("neutral", 0.85, 0, False), ("negative", 0.78, 3, True), ("positive", 0.92, 0, False)]:
                mon.update(emo, conf, streak, stress)
                print("Snapshot:", mon.get_snapshot())
    except Exception as e:
        print(f"\n[INFO] Live camera classifier note: {e}")
        print("To run the computer vision model with live webcam, install opencv-python and tensorflow.")


def run_game_menu():
    print("\n==========================================")
    print("         AURA STRESS-RELIEF GAMES         ")
    print("==========================================")
    print("1. Would You Rather")
    print("2. Story Builder")
    print("3. The Alphabet Game")
    print("4. Name, Place, Animal, Thing")
    print("5. Word Chain")
    print("6. Count Backwards (Grounding Exercise)")
    print("7. Higher or Lower")
    print("8. The Number Detective Game")
    print("9. The Memory Game")
    print("10. I Spy With My Little Eye (Camera Game)")
    print("11. Return to Main Menu")

    choice = input("\nSelect a game (1-11): ").strip()
    game_map = {
        "1": (2, "Would You Rather", "game_agents.would_you_rather", "would_you_rather"),
        "2": (3, "Story Builder", "game_agents.story_game", "story_game"),
        "3": (4, "The Alphabet Game", "game_agents.alphabet_game", "alphabet_game"),
        "4": (5, "Name, Place, Animal, Thing", "game_agents.name_place_animal_thing", "name_place_animal_thing"),
        "5": (6, "Word Chain", "game_agents.word_chain", "word_chain"),
        "6": (7, "Count Backwards", "game_agents.count_backwards", "count_backwards"),
        "7": (8, "Higher or Lower", "game_agents.higher_or_lower", "higher_or_lower"),
        "8": (9, "The Number Detective Game", "game_agents.number_detective", "Number_detective"),
        "9": (10, "The Memory Game", "game_agents.memory_game", "memory_game"),
        "10": (1, "I Spy With My Little Eye", "game_agents.i_spy", "i_spy"),
    }
    if choice not in game_map:
        print("Returning to main menu...")
        return

    game_id, game_name, mod_name, fn_name = game_map[choice]
    try:
        from datetime import datetime, timezone as dt_timezone
        import importlib

        fn = getattr(importlib.import_module(mod_name), fn_name)
        started_at = datetime.now(dt_timezone.utc)
        result = fn()
        ended_at = datetime.now(dt_timezone.utc)
        try:
            from aura_db import crud

            crud.create_game_session(
                user_id="user_001",
                game_id=game_id,
                game_name=game_name,
                start_session=started_at,
                end_session=ended_at,
                difficulty_reduced=bool((result or {}).get("difficulty_reduced", False)),
                end_action=(result or {}).get("action", "completed"),
                end_reason=(result or {}).get("reason"),
                duration_sec=max(0, int((ended_at - started_at).total_seconds())),
            )
        except Exception:
            pass
    except Exception as e:
        print(f"\n[NOTE] Game session ended or requires additional library: {e}")


def run_diagnostics():
    print("\n==========================================")
    print("       AURA SYSTEM DIAGNOSTICS            ")
    print("==========================================")
    import platform
    print(f"• Operating System: {platform.system()} {platform.release()}")
    print(f"• Python Version: {platform.python_version()}")

    # RAM check
    try:
        import ctypes
        class M(ctypes.Structure):
            _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong), ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong)]
        m = M()
        m.dwLength = ctypes.sizeof(m)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
        print(f"• System RAM: {m.ullTotalPhys/(1024**3):.1f} GB (Available: {m.ullAvailPhys/(1024**3):.1f} GB)")
    except Exception:
        pass

    # Ollama check
    try:
        import ollama
        models = ollama.list().get("models", [])
        m_names = [m.model for m in models]
        print(f"• Ollama Connection: OK (Installed models: {', '.join(m_names) if m_names else 'None'})")
    except Exception as e:
        print(f"• Ollama Connection: Failed ({e})")

    # Module imports
    for mod in ["onboarding", "Reminder_engine", "Reminder_parser", "Time_utils", "aura_conversation_engine"]:
        try:
            __import__(mod)
            print(f"• {mod}: Ready")
        except Exception as e:
            print(f"• {mod}: Error ({e})")

    # Game Agents
    try:
        import Game_agents
        print("• Game Agents (10 games): Ready")
    except Exception as e:
        print(f"• Game Agents: Error ({e})")

    # SQLite / Django Database check
    try:
        from aura_db import crud
        print(
            "• SQLite Database (db.sqlite3): Connected "
            f"(users={crud.list_user_profiles().count()}, "
            f"conv={len(crud.list_conversations())}, "
            f"emotions={crud.list_stress_emotions().count()}, "
            f"games={crud.list_game_sessions().count()}, "
            f"hw={crud.list_hardware_interrupts().count()}, "
            f"music={crud.list_music().count()})"
        )
    except Exception as e:
        print(f"• SQLite Database: Error ({e})")

    # Model Files
    for fn in ["Stress classification/best3.pt", "Stress classification/ResNet50_Emotion_Final (1).keras", "Game_agents/I SPY MY LITTLE EYE/yolov8x.pt"]:
        p = PROJECT_ROOT / fn
        status = f"Found ({p.stat().st_size / (1024*1024):.1f} MB)" if p.exists() else "Missing"
        print(f"• Model Weights [{p.name}]: {status}")


def run_database_menu():
    print("\n==========================================")
    print("      AURA DATABASE & MUSIC LIBRARY       ")
    print("==========================================")
    try:
        from aura_db import crud
        print("Table Counts (SQLite: db.sqlite3):")
        print(f"  • user_profile:         {crud.list_user_profiles().count()}")
        print(f"  • conversation_history: {len(crud.list_conversations())}")
        print(f"  • stress_and_emotion:   {crud.list_stress_emotions().count()}")
        print(f"  • game_sessions:        {crud.list_game_sessions().count()}")
        print(f"  • hardware_interrupts:  {crud.list_hardware_interrupts().count()}")
        print(f"  • music:                {crud.list_music().count()}")
        print("\nTop Calming Music Tracks:")
        for track in crud.recommend_music(limit=5):
            print(f"  [{track.id}] {track.title} — {track.artist or 'Unknown'} (mood: {track.mood}, eff: {track.stress_effectiveness}, plays: {track.play_count})")
    except Exception as e:
        print(f"[ERROR] Could not query database: {e}")


def main():
    while True:
        print_banner()
        print("Please choose an option:")
        print("  1. Run Full AURA Experience (Conversation + Games + Reminders + Profile)")
        print("  2. User Onboarding & Setup")
        print("  3. Reminder Engine & Scheduler")
        print("  4. Stress & Emotion Classification")
        print("  5. Play a Stress-Relief Mini Game (10 games available)")
        print("  6. System Health & Diagnostics")
        print("  7. View Database Summary & Music Library")
        print("  8. Exit")

        choice = input("\nEnter your choice (1-8): ").strip()
        if choice == "1":
            run_full_aura()
        elif choice == "2":
            run_onboarding_menu()
        elif choice == "3":
            run_reminder_menu()
        elif choice == "4":
            run_stress_menu()
        elif choice == "5":
            run_game_menu()
        elif choice == "6":
            run_diagnostics()
        elif choice == "7":
            run_database_menu()
        elif choice == "8":
            print("\nShutting down AURA. Goodbye! 🤖✨")
            break
        else:
            print("\nInvalid choice. Please choose 1-8.")
        
        input("\nPress Enter to continue...")


if __name__ == "__main__":
    main()
