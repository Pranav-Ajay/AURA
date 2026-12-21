from django.contrib import admin

from .models import (
    ConversationHistory,
    GameSession,
    HardwareInterrupt,
    Music,
    StressAndEmotion,
    UserProfile,
)

admin.site.site_header = "AURA Administration"
admin.site.site_title = "AURA Admin Portal"
admin.site.index_title = "Artificial User Relief Assistant — Database Management"


class ConversationInline(admin.TabularInline):
    model = ConversationHistory
    extra = 0
    fields = ("session_id", "role", "content", "stress_at_turn", "created_at")
    readonly_fields = ("created_at",)
    show_change_link = True


class EmotionInline(admin.TabularInline):
    model = StressAndEmotion
    extra = 0
    fields = ("stress_level", "confidence", "source", "active_context", "recorded_at")
    readonly_fields = ("recorded_at",)
    show_change_link = True


class GameSessionInline(admin.TabularInline):
    model = GameSession
    extra = 0
    fields = ("game_id", "game_name", "duration_sec", "difficulty_reduced", "end_action", "played_at")
    readonly_fields = ("played_at",)
    show_change_link = True


class HardwareInterruptInline(admin.TabularInline):
    model = HardwareInterrupt
    extra = 0
    fields = ("event_type", "battery_voltage", "battery_percent", "details", "occurred_at")
    readonly_fields = ("occurred_at",)
    show_change_link = True


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user_id", "name", "communication_style", "privacy_option", "onboarded_at", "updated_at")
    search_fields = ("user_id", "name", "primary_name", "pet_name", "interests", "calming_preferences")
    list_filter = ("communication_style", "privacy_option", "onboarded_at")
    readonly_fields = ("onboarded_at", "updated_at")
    inlines = (ConversationInline, EmotionInline, GameSessionInline, HardwareInterruptInline)


@admin.register(ConversationHistory)
class ConversationHistoryAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "session_id", "role", "short_content", "stress_at_turn", "created_at")
    list_filter = ("role", "stress_at_turn", "created_at")
    search_fields = ("id", "user__user_id", "user__name", "session_id", "content")
    readonly_fields = ("created_at",)
    date_hierarchy = "created_at"
    raw_id_fields = ("user",)

    @admin.display(description="Content")
    def short_content(self, obj: ConversationHistory) -> str:
        text = obj.content or ""
        return text if len(text) <= 60 else f"{text[:57]}..."


@admin.register(StressAndEmotion)
class StressAndEmotionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "stress_level", "confidence", "source", "active_context", "recorded_at")
    list_filter = ("stress_level", "source", "recorded_at")
    search_fields = ("id", "user__user_id", "user__name", "active_context")
    readonly_fields = ("recorded_at",)
    date_hierarchy = "recorded_at"
    raw_id_fields = ("user",)


@admin.register(GameSession)
class GameSessionAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "user",
        "game_id",
        "game_name",
        "duration_sec",
        "difficulty_reduced",
        "end_action",
        "played_at",
    )
    list_filter = ("game_name", "difficulty_reduced", "end_action", "played_at")
    search_fields = ("id", "user__user_id", "user__name", "game_name", "end_reason")
    readonly_fields = ("played_at",)
    date_hierarchy = "played_at"
    raw_id_fields = ("user",)


@admin.register(HardwareInterrupt)
class HardwareInterruptAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "event_type", "battery_voltage", "battery_percent", "occurred_at")
    list_filter = ("event_type", "occurred_at")
    search_fields = ("id", "user__user_id", "user__name", "event_type", "details")
    readonly_fields = ("occurred_at",)
    date_hierarchy = "occurred_at"
    raw_id_fields = ("user",)


@admin.register(Music)
class MusicAdmin(admin.ModelAdmin):
    list_display = (
        "id",
        "title",
        "artist",
        "mood",
        "genre",
        "language",
        "play_count",
        "stress_effectiveness",
        "last_played",
    )
    list_filter = ("mood", "genre", "language")
    search_fields = ("title", "artist", "file_path", "mood", "genre")
    readonly_fields = ("added_at",)
    ordering = ("-stress_effectiveness", "title")
