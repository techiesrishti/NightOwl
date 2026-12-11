from datetime import timedelta

from django.conf import settings
from django.core.mail import send_mail
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import UserProfile
from apps.sleep.models import BedtimeAlert


class Command(BaseCommand):
    help = "Send email notifications for unsent bedtime alerts due in the next 5 minutes."

    def handle(self, *args, **options):
        now = timezone.now()
        window_start = now - timedelta(minutes=5)
        window_end = now + timedelta(minutes=5)

        alerts = BedtimeAlert.objects.select_related("user").filter(
            sent=False,
            bedtime_at__gte=window_start,
            bedtime_at__lte=window_end,
        )

        sent_count = 0
        for alert in alerts:
            user = alert.user
            profile, _ = UserProfile.objects.get_or_create(user=user)
            if not profile.email_alerts or not user.email:
                continue

            local_bedtime = timezone.localtime(alert.bedtime_at).strftime("%H:%M")
            message = (
                f"Hi {user.username},\n\n"
                f"Your optimal bedtime tonight is {local_bedtime}. "
                "Start winding down, dim your screens, and get ready for restorative rest.\n\n"
                "— NightOwl"
            )
            send_mail(
                subject="🌙 Time to wind down",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
            alert.sent = True
            alert.sent_at = now
            alert.save(update_fields=["sent", "sent_at"])
            sent_count += 1

        self.stdout.write(self.style.SUCCESS(f"Sent {sent_count} bedtime alert(s)."))
