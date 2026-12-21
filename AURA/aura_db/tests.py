"""Comprehensive tests for AURA Django models, CRUD, constraints, admin, and integration."""

from datetime import timedelta
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import ValidationError
from django.db import IntegrityError, connection
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from aura_db import crud
from aura_db.models import (
    ConversationHistory,
    GameSession,
    HardwareInterrupt,
    Music,
    StressAndEmotion,
    UserProfile,
)


class AuraSchemaAndCrudTests(TestCase):
    def test_exact_tables_exist_in_sqlite(self):
        tables = set(connection.introspection.table_names())
        expected = {
            "user_profile",
            "conversation_history",
            "stress_and_emotion",
            "game_sessions",
            "hardware_interrupts",
            "music",
        }
        self.assertTrue(expected.issubset(tables), f"Missing tables: {expected - tables}")

    def test_duration_sec_is_integer_column(self):
        with connection.cursor() as cursor:
            cursor.execute("PRAGMA table_info(game_sessions)")
            cols = {row[1]: row[2].upper() for row in cursor.fetchall()}
        self.assertIn("duration_sec", cols)
        self.assertIn("INT", cols["duration_sec"])

    def test_crud_all_six_tables(self):
        # 1. user_profile
        user = crud.create_user_profile(
            user_id="u_test",
            name="Tester",
            interests=["music", "chess"],
            calming_preferences=["breathing"],
            primary_name="Tester",
            pet_name="Tess",
            privacy_option="2",
        )
        self.assertEqual(crud.get_user_profile("u_test").name, "Tester")
        crud.update_user_profile("u_test", name="Updated Tester")
        self.assertEqual(crud.get_user_profile("u_test").name, "Updated Tester")

        # 2. conversation_history
        msg = crud.create_conversation_message(
            user_id="u_test",
            role="user",
            content="Feeling tired today.",
            session_id="sess_t1",
            stress_at_turn="high",
        )
        self.assertEqual(crud.get_conversation_message(msg.id).content, "Feeling tired today.")
        crud.update_conversation_message(msg.id, stress_at_turn="moderate")
        self.assertEqual(crud.get_conversation_message(msg.id).stress_at_turn, "moderate")
        self.assertTrue(crud.delete_conversation_message(msg.id))
        self.assertIsNone(crud.get_conversation_message(msg.id))

        # 3. stress_and_emotion
        emo = crud.create_stress_emotion(
            user_id="u_test",
            stress_level="high",
            confidence=0.87,
            source="camera",
            active_context="unit_test",
        )
        self.assertAlmostEqual(crud.get_stress_emotion(emo.id).confidence, 0.87)
        crud.update_stress_emotion(emo.id, stress_level="low", confidence=0.95)
        self.assertEqual(crud.get_stress_emotion(emo.id).stress_level, "low")
        self.assertTrue(crud.delete_stress_emotion(emo.id))

        # 4. game_sessions (auto-compute duration_sec)
        start = timezone.now() - timedelta(seconds=125)
        end = timezone.now()
        gs = crud.create_game_session(
            user_id="u_test",
            game_id=7,
            game_name="Count Backwards",
            start_session=start,
            end_session=end,
            difficulty_reduced=True,
            end_action="completed",
        )
        self.assertIsInstance(gs.duration_sec, int)
        self.assertGreaterEqual(gs.duration_sec, 124)
        crud.update_game_session(gs.id, end_reason="all_done", duration_sec=130)
        self.assertEqual(crud.get_game_session(gs.id).duration_sec, 130)
        self.assertTrue(crud.delete_game_session(gs.id))

        # 5. hardware_interrupts
        hw = crud.create_hardware_interrupt(
            user_id="u_test",
            event_type="low_battery",
            battery_voltage=Decimal("6.80"),
            battery_percent=15,
            details="Unit test battery alert",
        )
        self.assertEqual(crud.get_hardware_interrupt(hw.id).battery_percent, 15)
        crud.update_hardware_interrupt(hw.id, battery_percent=14)
        self.assertEqual(crud.get_hardware_interrupt(hw.id).battery_percent, 14)
        self.assertTrue(crud.delete_hardware_interrupt(hw.id))

        # 6. music
        track = crud.create_music(
            title="Test Rain",
            file_path="media/test_rain.mp3",
            artist="Test Artist",
            mood="calm",
            genre="Ambient",
            stress_effectiveness=90,
            language="Instrumental",
        )
        self.assertEqual(track.id, 1)
        played = crud.record_music_play(track.id)
        self.assertEqual(played.play_count, 1)
        self.assertIsNotNone(played.last_played)
        crud.update_music(track.id, stress_effectiveness=95)
        self.assertEqual(crud.get_music(track.id).stress_effectiveness, 95)
        self.assertTrue(crud.delete_music(track.id))

        # Delete user_profile
        self.assertTrue(crud.delete_user_profile(user.user_id))
        self.assertIsNone(crud.get_user_profile(user.user_id))

    def test_cascade_delete_from_user_profile(self):
        crud.create_user_profile(user_id="u_cascade", name="Cascade")
        crud.create_conversation_message("u_cascade", "user", "hi")
        crud.create_stress_emotion("u_cascade", "negative", 0.7, "camera")
        crud.create_game_session("u_cascade", game_id=2, game_name="Would You Rather", duration_sec=60)
        crud.create_hardware_interrupt("u_cascade", event_type="touch_sensor", battery_percent=80)

        crud.delete_user_profile("u_cascade")
        self.assertEqual(ConversationHistory.objects.filter(user_id="u_cascade").count(), 0)
        self.assertEqual(StressAndEmotion.objects.filter(user_id="u_cascade").count(), 0)
        self.assertEqual(GameSession.objects.filter(user_id="u_cascade").count(), 0)
        self.assertEqual(HardwareInterrupt.objects.filter(user_id="u_cascade").count(), 0)

    def test_validation_and_constraints(self):
        crud.create_user_profile(user_id="u_val", name="Validator")

        with self.assertRaises(ValidationError):
            crud.create_conversation_message("u_val", "invalid_role", "oops")

        with self.assertRaises(ValidationError):
            crud.create_stress_emotion("u_val", "high", confidence=1.5)

        with self.assertRaises(ValidationError):
            crud.create_game_session("u_val", game_id=1, game_name="I Spy", duration_sec=-10)

        now = timezone.now()
        with self.assertRaises(ValidationError):
            crud.create_game_session("u_val", game_id=1, start_session=now, end_session=now - timedelta(seconds=5))

        with self.assertRaises(ValidationError):
            crud.create_hardware_interrupt("u_val", "low_battery", battery_percent=150)

        crud.create_music(title="Track A", file_path="media/dup.mp3")
        with self.assertRaises((ValidationError, IntegrityError)):
            crud.create_music(title="Track B", file_path="media/dup.mp3")

    def test_profile_manager_uses_database(self):
        import onboarding

        json_path = Path("nonexistent_test_profile.json")
        pm = onboarding.ProfileManager(profile_path=str(json_path), user_id="u_pm")
        pm.save_profile(
            {
                "name": "Riya",
                "primary_name": "Riya",
                "pet_name": "Ri",
                "privacy_option": "3",
                "interests": ["music", "yoga"],
                "calming_preferences": ["deep breathing"],
            }
        )
        self.assertFalse(json_path.exists())

        pm_restarted = onboarding.ProfileManager(profile_path=str(json_path), user_id="u_pm")
        self.assertTrue(pm_restarted.is_onboarded())
        prof = pm_restarted.get_profile()
        self.assertEqual(prof["name"], "Riya")
        self.assertEqual(prof["pet_name"], "Ri")
        self.assertEqual(prof["privacy_option"], "3")
        self.assertEqual(prof["interests"], ["music", "yoga"])

    def test_dashboard_and_api_endpoints(self):
        resp = self.client.get(reverse("aura-dashboard"))
        self.assertEqual(resp.status_code, 200)

        api = self.client.get(reverse("aura-api-summary"))
        self.assertEqual(api.status_code, 200)
        data = api.json()
        self.assertIn("user_profile", data["tables"])
        self.assertIn("music", data["tables"])
