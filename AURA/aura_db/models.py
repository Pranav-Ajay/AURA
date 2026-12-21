"""
Django ORM models for AURA (Artificial User Relief Assistant).

Converted from the provided SQL schema with SQLite compatibility fixes:
- Omitted MySQL-only `CREATE DATABASE AURA;` and `SHOW TABLES;` statements.
- Replaced `TIMESTAMP DEFAULT CURRENT_TIMESTAMP` with DateTimeField defaults.
- Converted `game_sessions.duration_sec` from `TIME` to `IntegerField` (seconds).
- Preserved exact table names (`db_table`), primary keys, `user_id` foreign keys
  with `ON DELETE CASCADE`, and unique constraint on `music.file_path`.
- Added validation, check constraints, and query-supporting indexes.
"""

import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone


def _new_uuid(prefix: str = "") -> str:
    token = uuid.uuid4().hex
    return f"{prefix}{token}"[:50]


def generate_conversation_id() -> str:
    return _new_uuid("conv_")


def generate_emotion_id() -> str:
    return _new_uuid("emo_")


def generate_game_session_id() -> str:
    return _new_uuid("game_")


def generate_hardware_id() -> str:
    return _new_uuid("hw_")


class UserProfile(models.Model):
    """Stores user identity, communication style, interests, and calming preferences."""

    PRIVACY_CHOICES = [
        ("1", "Only when explicitly asked"),
        ("2", "Only during active conversations"),
        ("3", "Whenever active (except private mode)"),
        ("4", "Always monitor surroundings"),
        ("5", "Custom preference"),
    ]

    user_id = models.CharField(
        max_length=30,
        primary_key=True,
        validators=[MinLengthValidator(1)],
    )
    name = models.CharField(max_length=100, null=True, blank=True)
    communication_style = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        default="warm and supportive",
    )
    interests = models.TextField(
        null=True,
        blank=True,
        help_text="JSON array or comma-separated list of user interests.",
    )
    calming_preferences = models.TextField(
        null=True,
        blank=True,
        help_text="JSON array or comma-separated list of calming activities.",
    )
    # Optional compatibility fields matching onboarding.py prompts
    primary_name = models.CharField(max_length=100, null=True, blank=True)
    pet_name = models.CharField(max_length=100, null=True, blank=True)
    privacy_option = models.CharField(
        max_length=1,
        choices=PRIVACY_CHOICES,
        null=True,
        blank=True,
        default="1",
    )
    custom_privacy_preference = models.TextField(null=True, blank=True)
    onboarded_at = models.DateTimeField(default=timezone.now)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "user_profile"
        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"
        ordering = ["-updated_at"]
        indexes = [
            models.Index(fields=["name"], name="idx_user_name"),
            models.Index(fields=["onboarded_at"], name="idx_user_onboarded_at"),
        ]

    def __str__(self) -> str:
        return f"{self.name or 'Unnamed'} ({self.user_id})"


class ConversationHistory(models.Model):
    """Stores individual conversational turns for each user and session."""

    ROLE_CHOICES = [
        ("user", "User"),
        ("assistant", "Assistant"),
        ("system", "System"),
    ]

    id = models.CharField(
        max_length=50,
        primary_key=True,
        default=generate_conversation_id,
    )
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="conversation_history",
    )
    session_id = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField(null=True, blank=True)
    stress_at_turn = models.CharField(max_length=50, null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "conversation_history"
        verbose_name = "Conversation Message"
        verbose_name_plural = "Conversation History"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "created_at"], name="idx_conv_user_created"),
            models.Index(fields=["session_id", "created_at"], name="idx_conv_sess_created"),
            models.Index(fields=["user", "session_id"], name="idx_conv_user_session"),
        ]

    def clean(self):
        if self.role:
            self.role = self.role.strip().lower()
        valid_roles = {choice for choice, _ in self.ROLE_CHOICES}
        if self.role not in valid_roles:
            raise ValidationError({"role": f"Role must be one of: {', '.join(sorted(valid_roles))}."})

    def __str__(self) -> str:
        snippet = (self.content or "")[:40]
        return f"[{self.role}] {self.user_id}: {snippet}"


class StressAndEmotion(models.Model):
    """Stores detected stress and emotional states from camera, text, or voice."""

    SOURCE_CHOICES = [
        ("camera", "Camera (CV)"),
        ("text", "Text (NLP)"),
        ("voice", "Voice"),
        ("multimodal", "Multimodal"),
        ("simulation", "Simulation"),
        ("manual", "Manual"),
    ]

    id = models.CharField(
        max_length=50,
        primary_key=True,
        default=generate_emotion_id,
    )
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="stress_emotions",
    )
    stress_level = models.CharField(max_length=50, db_index=True)
    confidence = models.FloatField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0.0), MaxValueValidator(1.0)],
        help_text="Confidence score between 0.0 and 1.0.",
    )
    source = models.CharField(
        max_length=50,
        null=True,
        blank=True,
        choices=SOURCE_CHOICES,
        db_index=True,
    )
    active_context = models.CharField(max_length=100, null=True, blank=True)
    recorded_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "stress_and_emotion"
        verbose_name = "Stress & Emotion Record"
        verbose_name_plural = "Stress & Emotion Records"
        ordering = ["-recorded_at"]
        indexes = [
            models.Index(fields=["user", "recorded_at"], name="idx_emo_user_recorded"),
            models.Index(fields=["stress_level", "recorded_at"], name="idx_emo_level_recorded"),
            models.Index(fields=["source", "recorded_at"], name="idx_emo_source_recorded"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(confidence__isnull=True) | (Q(confidence__gte=0.0) & Q(confidence__lte=1.0)),
                name="chk_emo_confidence_range",
            ),
        ]

    def __str__(self) -> str:
        conf_str = f"{self.confidence:.2f}" if self.confidence is not None else "n/a"
        return f"{self.user_id} - {self.stress_level} ({conf_str})"


class GameSession(models.Model):
    """Stores interactive stress-relief mini-game sessions and durations (in seconds)."""

    id = models.CharField(
        max_length=50,
        primary_key=True,
        default=generate_game_session_id,
    )
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="game_sessions",
    )
    game_id = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(100)],
    )
    game_name = models.CharField(max_length=100, null=True, blank=True)
    start_session = models.DateTimeField(null=True, blank=True)
    end_session = models.DateTimeField(null=True, blank=True)
    difficulty_reduced = models.BooleanField(default=False)
    end_action = models.CharField(max_length=50, null=True, blank=True)
    end_reason = models.CharField(max_length=100, null=True, blank=True)
    # Converted from SQL `TIME` to `IntegerField` representing seconds
    duration_sec = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text="Total duration of the game session in seconds.",
    )
    played_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "game_sessions"
        verbose_name = "Game Session"
        verbose_name_plural = "Game Sessions"
        ordering = ["-played_at"]
        indexes = [
            models.Index(fields=["user", "played_at"], name="idx_game_user_played"),
            models.Index(fields=["game_id", "played_at"], name="idx_game_id_played"),
            models.Index(fields=["end_action"], name="idx_game_end_action"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(duration_sec__isnull=True) | Q(duration_sec__gte=0),
                name="chk_game_duration_non_negative",
            ),
        ]

    def clean(self):
        if self.start_session and self.end_session and self.end_session < self.start_session:
            raise ValidationError({"end_session": "end_session cannot be earlier than start_session."})
        if self.duration_sec is None and self.start_session and self.end_session:
            self.duration_sec = max(0, int((self.end_session - self.start_session).total_seconds()))

    def save(self, *args, **kwargs):
        if self.duration_sec is None and self.start_session and self.end_session:
            delta = (self.end_session - self.start_session).total_seconds()
            self.duration_sec = max(0, int(delta))
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        dur = f"{self.duration_sec}s" if self.duration_sec is not None else "n/a"
        return f"{self.game_name or f'Game #{self.game_id}'} ({self.user_id}, {dur})"


class HardwareInterrupt(models.Model):
    """Stores robot hardware events such as battery alerts, buttons, and sensor triggers."""

    id = models.CharField(
        max_length=50,
        primary_key=True,
        default=generate_hardware_id,
    )
    user = models.ForeignKey(
        UserProfile,
        on_delete=models.CASCADE,
        db_column="user_id",
        related_name="hardware_interrupts",
    )
    event_type = models.CharField(max_length=50, db_index=True)
    battery_voltage = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    battery_percent = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    details = models.TextField(null=True, blank=True)
    occurred_at = models.DateTimeField(default=timezone.now, db_index=True)

    class Meta:
        db_table = "hardware_interrupts"
        verbose_name = "Hardware Interrupt"
        verbose_name_plural = "Hardware Interrupts"
        ordering = ["-occurred_at"]
        indexes = [
            models.Index(fields=["user", "occurred_at"], name="idx_hw_user_occurred"),
            models.Index(fields=["event_type", "occurred_at"], name="idx_hw_event_occurred"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(battery_percent__isnull=True) | (Q(battery_percent__gte=0) & Q(battery_percent__lte=100)),
                name="chk_hw_battery_pct_range",
            ),
            models.CheckConstraint(
                condition=Q(battery_voltage__isnull=True) | Q(battery_voltage__gte=Decimal("0.00")),
                name="chk_hw_battery_voltage_non_neg",
            ),
        ]

    def __str__(self) -> str:
        pct = f" ({self.battery_percent}%)" if self.battery_percent is not None else ""
        return f"{self.event_type}{pct} - {self.user_id}"


class Music(models.Model):
    """Stores relaxation music tracks, mood tags, playback stats, and effectiveness."""

    id = models.IntegerField(
        primary_key=True,
        validators=[MinValueValidator(1)],
    )
    title = models.CharField(max_length=100)
    artist = models.CharField(max_length=100, null=True, blank=True)
    mood = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    genre = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    file_path = models.CharField(max_length=255, unique=True)
    added_at = models.DateTimeField(default=timezone.now)
    play_count = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0)],
    )
    last_played = models.DateTimeField(null=True, blank=True)
    stress_effectiveness = models.IntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
        help_text="Effectiveness score from 0 to 100.",
    )
    language = models.CharField(max_length=30, null=True, blank=True, db_index=True)

    class Meta:
        db_table = "music"
        verbose_name = "Music Track"
        verbose_name_plural = "Music Library"
        ordering = ["-stress_effectiveness", "title"]
        indexes = [
            models.Index(fields=["mood", "language"], name="idx_music_mood_lang"),
            models.Index(fields=["stress_effectiveness"], name="idx_music_effectiveness"),
            models.Index(fields=["genre", "mood"], name="idx_music_genre_mood"),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(play_count__gte=0),
                name="chk_music_play_count_non_neg",
            ),
            models.CheckConstraint(
                condition=Q(stress_effectiveness__isnull=True)
                | (Q(stress_effectiveness__gte=0) & Q(stress_effectiveness__lte=100)),
                name="chk_music_effectiveness_range",
            ),
        ]

    def __str__(self) -> str:
        artist = f" - {self.artist}" if self.artist else ""
        return f"{self.title}{artist}"
