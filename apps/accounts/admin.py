from django.contrib import admin

from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "target_wake", "chronotype", "ideal_sleep", "email_alerts")
    list_filter = ("chronotype", "email_alerts")
    search_fields = ("user__username", "user__email")
