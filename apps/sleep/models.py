from datetime import date, datetime, time, timedelta
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models


def _coerce_time(value):
    if isinstance(value, str):
        return time.fromisoformat(value)
    return value


class SleepLog(models.Model):
    """Daily sleep entry for a user."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="sleep_logs",
    )
    log_date = models.DateField()
    bedtime = models.TimeField()
    wake_time = models.TimeField()
    slept_hours = models.FloatField(editable=False)
    quality = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    mood = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    notes = models.TextField(blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-log_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "log_date"],
                name="unique_user_log_date",
            )
        ]

    def calculate_slept_hours(self) -> float:
        bed = _coerce_time(self.bedtime)
        wake = _coerce_time(self.wake_time)
        anchor = date(2000, 1, 1)
        bed_dt = datetime.combine(anchor, bed)
        wake_dt = datetime.combine(anchor, wake)
        if wake_dt <= bed_dt:
            wake_dt += timedelta(days=1)
        return round((wake_dt - bed_dt).total_seconds() / 3600.0, 2)

    def save(self, *args, **kwargs):
        self.slept_hours = self.calculate_slept_hours()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.user.username} - {self.log_date} ({self.slept_hours}h)"


class BedtimeAlert(models.Model):
    """Scheduled bedtime wind-down email alert."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="bedtime_alerts",
    )
    alert_date = models.DateField()
    bedtime_at = models.DateTimeField()
    sent = models.BooleanField(default=False)
    sent_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-alert_date"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "alert_date"],
                name="unique_user_alert_date",
            )
        ]

    def __str__(self) -> str:
        status = "sent" if self.sent else "pending"
        return f"{self.user.username} - {self.alert_date} @ {self.bedtime_at} ({status})"
