from django.db.models import Avg
from django.http import JsonResponse
from django.shortcuts import render

from .models import (
    ConversationHistory,
    GameSession,
    HardwareInterrupt,
    Music,
    StressAndEmotion,
    UserProfile,
)


def dashboard_view(request):
    context = {
        "counts": {
            "users": UserProfile.objects.count(),
            "conversations": ConversationHistory.objects.count(),
            "emotions": StressAndEmotion.objects.count(),
            "games": GameSession.objects.count(),
            "hardware": HardwareInterrupt.objects.count(),
            "music": Music.objects.count(),
        },
        "avg_game_duration": GameSession.objects.aggregate(avg=Avg("duration_sec"))["avg"] or 0,
        "users": UserProfile.objects.all()[:10],
        "recent_conversations": ConversationHistory.objects.select_related("user").all()[:10],
        "recent_emotions": StressAndEmotion.objects.select_related("user").all()[:10],
        "recent_games": GameSession.objects.select_related("user").all()[:10],
        "recent_hardware": HardwareInterrupt.objects.select_related("user").all()[:10],
        "music_tracks": Music.objects.all()[:10],
    }
    return render(request, "aura_db/dashboard.html", context)


def api_summary(request):
    return JsonResponse(
        {
            "project": "AURA - Artificial User Relief Assistant",
            "database": "SQLite (db.sqlite3)",
            "tables": {
                "user_profile": UserProfile.objects.count(),
                "conversation_history": ConversationHistory.objects.count(),
                "stress_and_emotion": StressAndEmotion.objects.count(),
                "game_sessions": GameSession.objects.count(),
                "hardware_interrupts": HardwareInterrupt.objects.count(),
                "music": Music.objects.count(),
            },
        }
    )
