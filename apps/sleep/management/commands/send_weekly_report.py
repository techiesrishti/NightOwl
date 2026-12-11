from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import UserProfile
from apps.sleep.models import SleepLog
from apps.sleep.services.sleep_math import (
    compute_sleep_debt,
    mood_vs_debt_insight,
    optimal_bedtime,
)

User = get_user_model()


class Command(BaseCommand):
    help = "Send a weekly sleep summary email to each active user with email alerts enabled."

    def handle(self, *args, **options):
        today = timezone.localdate()
        week_start = today - timedelta(days=6)
        sent_count = 0

        for user in User.objects.filter(is_active=True):
            profile, _ = UserProfile.objects.get_or_create(user=user)
            if not profile.email_alerts or not user.email:
                continue

            all_logs = list(SleepLog.objects.filter(user=user).order_by("log_date"))
            weekly_logs = [log for log in all_logs if log.log_date >= week_start]

            debt = compute_sleep_debt(all_logs, ideal_sleep=profile.ideal_sleep)
            opt_bed = optimal_bedtime(
                profile.target_wake, debt, ideal_sleep=profile.ideal_sleep
            ).strftime("%H:%M")
            insight, _ = mood_vs_debt_insight(all_logs, ideal_sleep=profile.ideal_sleep)

            days_logged = len(weekly_logs)
            if days_logged:
                avg_sleep = round(sum(l.slept_hours for l in weekly_logs) / days_logged, 2)
                avg_quality = round(sum(l.quality for l in weekly_logs) / days_logged, 2)
                avg_mood = round(sum(l.mood for l in weekly_logs) / days_logged, 2)
            else:
                avg_sleep = avg_quality = avg_mood = 0.0

            message = (
                f"Hi {user.username},\n\n"
                f"Here is your NightOwl weekly sleep report ({week_start} to {today}):\n"
                f"- Days logged: {days_logged}\n"
                f"- Average sleep: {avg_sleep} hrs/night\n"
                f"- Average quality: {avg_quality}/5\n"
                f"- Average mood: {avg_mood}/5\n"
                f"- Current sleep debt: {debt} hrs\n"
                f"- Recommended bedtime tonight: {opt_bed}\n\n"
                f"Insight: {insight}\n\n"
                "— NightOwl"
            )

            send_mail(
                subject="🌙 Your NightOwl Weekly Sleep Summary",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            sent_count += 1

        self.stdout.write(self.style.SUCCESS(f"Sent {sent_count} weekly report(s)."))
