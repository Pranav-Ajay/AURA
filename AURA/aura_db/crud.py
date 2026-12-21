"""
CRUD operations for all six AURA database tables.
All functions call `setup_django()` automatically so they work seamlessly
from both Django views/commands and standalone CLI scripts.
"""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any, Iterable, Optional

from django.db.models import Max, QuerySet
from django.utils import timezone

from .bootstrap import setup_django

setup_django()

from .models import (  # noqa: E402
    ConversationHistory,
    GameSession,
    HardwareInterrupt,
    Music,
    StressAndEmotion,
    UserProfile,
)

DEFAULT_USER_ID = "user_001"


# ---------------------------------------------------------------------------
# Serialization Helpers
# ---------------------------------------------------------------------------
def _encode_list_field(value: Any) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, (list, tuple, set)):
        return json.dumps([str(item).strip() for item in value if str(item).strip()])
    return str(value)


def decode_list_field(value: Optional[str], default: Optional[list[str]] = None) -> list[str]:
    if not value:
        return list(default) if default is not None else []
    text = value.strip()
    if not text:
        return list(default) if default is not None else []
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [str(x) for x in parsed]
    except (ValueError, TypeError):
        pass
    return [item.strip() for item in text.split(",") if item.strip()]


def _ensure_user(user_id: str) -> UserProfile:
    user, _ = UserProfile.objects.get_or_create(
        user_id=user_id,
        defaults={
            "name": "Friend",
            "communication_style": "warm and supportive",
            "interests": _encode_list_field(["general conversation", "relaxation", "music"]),
            "calming_preferences": _encode_list_field(["light games", "gentle chat"]),
        },
    )
    return user


# ===========================================================================
# 1. user_profile CRUD
# ===========================================================================
def create_user_profile(
    user_id: str,
    name: Optional[str] = None,
    communication_style: str = "warm and supportive",
    interests: Any = None,
    calming_preferences: Any = None,
    primary_name: Optional[str] = None,
    pet_name: Optional[str] = None,
    privacy_option: Optional[str] = "1",
    custom_privacy_preference: Optional[str] = None,
) -> UserProfile:
    profile = UserProfile(
        user_id=user_id,
        name=name,
        communication_style=communication_style,
        interests=_encode_list_field(interests),
        calming_preferences=_encode_list_field(calming_preferences),
        primary_name=primary_name,
        pet_name=pet_name,
        privacy_option=privacy_option,
        custom_privacy_preference=custom_privacy_preference,
    )
    profile.full_clean()
    profile.save()
    return profile


def get_user_profile(user_id: str) -> Optional[UserProfile]:
    return UserProfile.objects.filter(user_id=user_id).first()


def list_user_profiles() -> QuerySet[UserProfile]:
    return UserProfile.objects.all()


def update_user_profile(user_id: str, **fields: Any) -> Optional[UserProfile]:
    profile = get_user_profile(user_id)
    if profile is None:
        return None
    for key, value in fields.items():
        if key in ("interests", "calming_preferences"):
            value = _encode_list_field(value)
        if hasattr(profile, key):
            setattr(profile, key, value)
    profile.full_clean()
    profile.save()
    return profile


def upsert_user_profile(user_id: str, **fields: Any) -> UserProfile:
    existing = get_user_profile(user_id)
    if existing is None:
        return create_user_profile(user_id=user_id, **fields)
    return update_user_profile(user_id, **fields)  # type: ignore[return-value]


def delete_user_profile(user_id: str) -> bool:
    deleted, _ = UserProfile.objects.filter(user_id=user_id).delete()
    return deleted > 0


# ===========================================================================
# 2. conversation_history CRUD
# ===========================================================================
def create_conversation_message(
    user_id: str,
    role: str,
    content: str,
    session_id: Optional[str] = None,
    stress_at_turn: Optional[str] = None,
    record_id: Optional[str] = None,
    created_at: Optional[datetime] = None,
) -> ConversationHistory:
    user = _ensure_user(user_id)
    kwargs: dict[str, Any] = {
        "user": user,
        "session_id": session_id,
        "role": (role or "user").strip().lower(),
        "content": content,
        "stress_at_turn": stress_at_turn,
    }
    if record_id:
        kwargs["id"] = record_id
    if created_at is not None:
        kwargs["created_at"] = created_at
    msg = ConversationHistory(**kwargs)
    msg.full_clean()
    msg.save()
    return msg


def get_conversation_message(record_id: str) -> Optional[ConversationHistory]:
    return ConversationHistory.objects.filter(id=record_id).first()


def list_conversations(
    user_id: Optional[str] = None,
    session_id: Optional[str] = None,
    limit: Optional[int] = None,
    chronological: bool = False,
) -> list[ConversationHistory]:
    qs = ConversationHistory.objects.select_related("user").all()
    if user_id:
        qs = qs.filter(user_id=user_id)
    if session_id:
        qs = qs.filter(session_id=session_id)
    qs = qs.order_by("created_at" if chronological else "-created_at")
    if limit is not None:
        if not chronological:
            return list(qs[:limit])
        records = list(qs.order_by("-created_at")[:limit])
        records.reverse()
        return records
    return list(qs)


def update_conversation_message(record_id: str, **fields: Any) -> Optional[ConversationHistory]:
    msg = get_conversation_message(record_id)
    if msg is None:
        return None
    for key, value in fields.items():
        if key == "user_id":
            msg.user = _ensure_user(value)
        elif hasattr(msg, key):
            setattr(msg, key, value)
    msg.full_clean()
    msg.save()
    return msg


def delete_conversation_message(record_id: str) -> bool:
    deleted, _ = ConversationHistory.objects.filter(id=record_id).delete()
    return deleted > 0


# ===========================================================================
# 3. stress_and_emotion CRUD
# ===========================================================================
def create_stress_emotion(
    user_id: str,
    stress_level: str,
    confidence: Optional[float] = None,
    source: Optional[str] = None,
    active_context: Optional[str] = None,
    record_id: Optional[str] = None,
    recorded_at: Optional[datetime] = None,
) -> StressAndEmotion:
    user = _ensure_user(user_id)
    kwargs: dict[str, Any] = {
        "user": user,
        "stress_level": (stress_level or "neutral").strip().lower(),
        "confidence": float(confidence) if confidence is not None else None,
        "source": source.strip().lower() if source else None,
        "active_context": active_context,
    }
    if record_id:
        kwargs["id"] = record_id
    if recorded_at is not None:
        kwargs["recorded_at"] = recorded_at
    rec = StressAndEmotion(**kwargs)
    rec.full_clean()
    rec.save()
    return rec


def get_stress_emotion(record_id: str) -> Optional[StressAndEmotion]:
    return StressAndEmotion.objects.filter(id=record_id).first()


def list_stress_emotions(
    user_id: Optional[str] = None,
    stress_level: Optional[str] = None,
    source: Optional[str] = None,
    limit: Optional[int] = None,
) -> QuerySet[StressAndEmotion]:
    qs = StressAndEmotion.objects.select_related("user").all()
    if user_id:
        qs = qs.filter(user_id=user_id)
    if stress_level:
        qs = qs.filter(stress_level=stress_level.strip().lower())
    if source:
        qs = qs.filter(source=source.strip().lower())
    if limit is not None:
        return qs[:limit]
    return qs


def update_stress_emotion(record_id: str, **fields: Any) -> Optional[StressAndEmotion]:
    rec = get_stress_emotion(record_id)
    if rec is None:
        return None
    for key, value in fields.items():
        if key == "user_id":
            rec.user = _ensure_user(value)
        elif hasattr(rec, key):
            setattr(rec, key, value)
    rec.full_clean()
    rec.save()
    return rec


def delete_stress_emotion(record_id: str) -> bool:
    deleted, _ = StressAndEmotion.objects.filter(id=record_id).delete()
    return deleted > 0


# ===========================================================================
# 4. game_sessions CRUD
# ===========================================================================
def create_game_session(
    user_id: str,
    game_id: Optional[int] = None,
    game_name: Optional[str] = None,
    start_session: Optional[datetime] = None,
    end_session: Optional[datetime] = None,
    difficulty_reduced: bool = False,
    end_action: Optional[str] = None,
    end_reason: Optional[str] = None,
    duration_sec: Optional[int] = None,
    record_id: Optional[str] = None,
    played_at: Optional[datetime] = None,
) -> GameSession:
    user = _ensure_user(user_id)
    kwargs: dict[str, Any] = {
        "user": user,
        "game_id": game_id,
        "game_name": game_name,
        "start_session": start_session,
        "end_session": end_session,
        "difficulty_reduced": bool(difficulty_reduced),
        "end_action": end_action,
        "end_reason": end_reason,
        "duration_sec": duration_sec,
    }
    if record_id:
        kwargs["id"] = record_id
    if played_at is not None:
        kwargs["played_at"] = played_at
    session = GameSession(**kwargs)
    session.full_clean()
    session.save()
    return session


def get_game_session(record_id: str) -> Optional[GameSession]:
    return GameSession.objects.filter(id=record_id).first()


def list_game_sessions(
    user_id: Optional[str] = None,
    game_id: Optional[int] = None,
    limit: Optional[int] = None,
) -> QuerySet[GameSession]:
    qs = GameSession.objects.select_related("user").all()
    if user_id:
        qs = qs.filter(user_id=user_id)
    if game_id is not None:
        qs = qs.filter(game_id=game_id)
    if limit is not None:
        return qs[:limit]
    return qs


def update_game_session(record_id: str, **fields: Any) -> Optional[GameSession]:
    session = get_game_session(record_id)
    if session is None:
        return None
    for key, value in fields.items():
        if key == "user_id":
            session.user = _ensure_user(value)
        elif hasattr(session, key):
            setattr(session, key, value)
    session.full_clean()
    session.save()
    return session


def delete_game_session(record_id: str) -> bool:
    deleted, _ = GameSession.objects.filter(id=record_id).delete()
    return deleted > 0


# ===========================================================================
# 5. hardware_interrupts CRUD
# ===========================================================================
def create_hardware_interrupt(
    user_id: str,
    event_type: str,
    battery_voltage: Optional[Decimal | float | str] = None,
    battery_percent: Optional[int] = None,
    details: Optional[str] = None,
    record_id: Optional[str] = None,
    occurred_at: Optional[datetime] = None,
) -> HardwareInterrupt:
    user = _ensure_user(user_id)
    voltage = Decimal(str(battery_voltage)) if battery_voltage is not None else None
    kwargs: dict[str, Any] = {
        "user": user,
        "event_type": event_type,
        "battery_voltage": voltage,
        "battery_percent": battery_percent,
        "details": details,
    }
    if record_id:
        kwargs["id"] = record_id
    if occurred_at is not None:
        kwargs["occurred_at"] = occurred_at
    event = HardwareInterrupt(**kwargs)
    event.full_clean()
    event.save()
    return event


def get_hardware_interrupt(record_id: str) -> Optional[HardwareInterrupt]:
    return HardwareInterrupt.objects.filter(id=record_id).first()


def list_hardware_interrupts(
    user_id: Optional[str] = None,
    event_type: Optional[str] = None,
    limit: Optional[int] = None,
) -> QuerySet[HardwareInterrupt]:
    qs = HardwareInterrupt.objects.select_related("user").all()
    if user_id:
        qs = qs.filter(user_id=user_id)
    if event_type:
        qs = qs.filter(event_type=event_type)
    if limit is not None:
        return qs[:limit]
    return qs


def update_hardware_interrupt(record_id: str, **fields: Any) -> Optional[HardwareInterrupt]:
    event = get_hardware_interrupt(record_id)
    if event is None:
        return None
    for key, value in fields.items():
        if key == "user_id":
            event.user = _ensure_user(value)
        elif key == "battery_voltage" and value is not None:
            event.battery_voltage = Decimal(str(value))
        elif hasattr(event, key):
            setattr(event, key, value)
    event.full_clean()
    event.save()
    return event


def delete_hardware_interrupt(record_id: str) -> bool:
    deleted, _ = HardwareInterrupt.objects.filter(id=record_id).delete()
    return deleted > 0


# ===========================================================================
# 6. music CRUD
# ===========================================================================
def _next_music_id() -> int:
    max_id = Music.objects.aggregate(m=Max("id"))["m"]
    return (max_id or 0) + 1


def create_music(
    title: str,
    file_path: str,
    music_id: Optional[int] = None,
    artist: Optional[str] = None,
    mood: Optional[str] = None,
    genre: Optional[str] = None,
    play_count: int = 0,
    last_played: Optional[datetime] = None,
    stress_effectiveness: Optional[int] = None,
    language: Optional[str] = None,
) -> Music:
    track = Music(
        id=music_id if music_id is not None else _next_music_id(),
        title=title,
        artist=artist,
        mood=mood.strip().lower() if mood else None,
        genre=genre,
        file_path=file_path,
        play_count=play_count,
        last_played=last_played,
        stress_effectiveness=stress_effectiveness,
        language=language,
    )
    track.full_clean()
    track.save()
    return track


def get_music(music_id: int) -> Optional[Music]:
    return Music.objects.filter(id=music_id).first()


def list_music(
    mood: Optional[str] = None,
    genre: Optional[str] = None,
    language: Optional[str] = None,
    limit: Optional[int] = None,
) -> QuerySet[Music]:
    qs = Music.objects.all()
    if mood:
        qs = qs.filter(mood__iexact=mood.strip())
    if genre:
        qs = qs.filter(genre__iexact=genre.strip())
    if language:
        qs = qs.filter(language__iexact=language.strip())
    if limit is not None:
        return qs[:limit]
    return qs


def recommend_music(
    mood: Optional[str] = None,
    language: Optional[str] = None,
    limit: int = 5,
) -> list[Music]:
    qs = list_music(mood=mood, language=language)
    results = list(qs.order_by("-stress_effectiveness", "-play_count")[:limit])
    if not results and mood:
        results = list(Music.objects.all().order_by("-stress_effectiveness", "-play_count")[:limit])
    return results


def record_music_play(music_id: int) -> Optional[Music]:
    track = get_music(music_id)
    if track is None:
        return None
    track.play_count = (track.play_count or 0) + 1
    track.last_played = timezone.now()
    track.full_clean()
    track.save()
    return track


def update_music(music_id: int, **fields: Any) -> Optional[Music]:
    track = get_music(music_id)
    if track is None:
        return None
    for key, value in fields.items():
        if hasattr(track, key):
            setattr(track, key, value)
    track.full_clean()
    track.save()
    return track


def delete_music(music_id: int) -> bool:
    deleted, _ = Music.objects.filter(id=music_id).delete()
    return deleted > 0
