import datetime
from django.conf import settings
from django.db import models


class UserProfile(models.Model):
    """Extended sleep preferences for each user."""

    CHRONOTYPE_EARLY = "early"
    CHRONOTYPE_INTERMEDIATE = "intermediate"
    CHRONOTYPE_NIGHT_OWL = "night_owl"
    CHRONOTYPE_CHOICES = [
        (CHRONOTYPE_EARLY, "Early Bird"),
        (CHRONOTYPE_INTERMEDIATE, "Intermediate"),
        (CHRONOTYPE_NIGHT_OWL, "Night Owl"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    target_wake = models.TimeField(default=datetime.time(7, 0))
    chronotype = models.CharField(
        max_length=20,
        choices=CHRONOTYPE_CHOICES,
        default=CHRONOTYPE_NIGHT_OWL,
    )
    ideal_sleep = models.FloatField(default=8.0)
    email_alerts = models.BooleanField(default=True)

    def __str__(self) -> str:
        return f"{self.user.username} profile ({self.get_chronotype_display()})"
