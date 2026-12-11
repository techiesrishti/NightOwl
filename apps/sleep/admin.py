from django.contrib import admin

from .models import BedtimeAlert, SleepLog


@admin.register(SleepLog)
class SleepLogAdmin(admin.ModelAdmin):
    list_display = ("user", "log_date", "bedtime", "wake_time", "slept_hours", "quality", "mood")
    list_filter = ("log_date", "quality", "mood")
    search_fields = ("user__username", "notes")
    readonly_fields = ("slept_hours", "created_at", "updated_at")


@admin.register(BedtimeAlert)
class BedtimeAlertAdmin(admin.ModelAdmin):
    list_display = ("user", "alert_date", "bedtime_at", "sent", "sent_at")
    list_filter = ("sent", "alert_date")
    search_fields = ("user__username",)
