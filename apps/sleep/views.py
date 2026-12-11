from datetime import datetime, timedelta

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserProfile

from .models import BedtimeAlert, SleepLog
from .serializers import (
    BedtimeAlertSerializer,
    DashboardSerializer,
    EnergyCurveResponseSerializer,
    InsightsResponseSerializer,
    SleepLogSerializer,
)
from .services.sleep_math import (
    compute_sleep_debt,
    energy_curve,
    mood_vs_debt_insight,
    optimal_bedtime,
)


def build_user_sleep_summary(user):
    """Aggregate sleep debt, 7-day metrics, energy curve, and correlation for a user."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    logs = list(SleepLog.objects.filter(user=user).order_by("log_date"))

    debt = compute_sleep_debt(logs, ideal_sleep=profile.ideal_sleep)
    today = timezone.localdate()
    week_cutoff = today - timedelta(days=6)
    recent_logs = [log for log in logs if log.log_date >= week_cutoff]

    if recent_logs:
        avg_sleep_7d = round(sum(l.slept_hours for l in recent_logs) / len(recent_logs), 2)
        avg_quality = round(sum(l.quality for l in recent_logs) / len(recent_logs), 2)
        avg_mood = round(sum(l.mood for l in recent_logs) / len(recent_logs), 2)
    else:
        avg_sleep_7d = 0.0
        avg_quality = 0.0
        avg_mood = 0.0

    opt_bed = optimal_bedtime(profile.target_wake, debt, ideal_sleep=profile.ideal_sleep)
    now = timezone.localtime()
    curve = energy_curve(now, debt, target_wake=profile.target_wake)
    insight, correlation = mood_vs_debt_insight(logs, ideal_sleep=profile.ideal_sleep)

    # Running debt points for scatter plot
    points = []
    running_debt = 0.0
    for log in logs:
        delta = profile.ideal_sleep - log.slept_hours
        if delta > 0:
            running_debt += delta
        elif delta < 0:
            running_debt = max(0.0, running_debt * 0.9)
        points.append(
            {
                "date": log.log_date.isoformat(),
                "debt": round(running_debt, 2),
                "mood": log.mood,
                "slept_hours": log.slept_hours,
            }
        )

    return {
        "profile": profile,
        "debt": debt,
        "avg_sleep_7d": avg_sleep_7d,
        "avg_quality": avg_quality,
        "avg_mood": avg_mood,
        "days_logged": len(recent_logs),
        "optimal_bedtime_time": opt_bed,
        "optimal_bedtime": opt_bed.strftime("%H:%M"),
        "target_wake": profile.target_wake.strftime("%H:%M"),
        "energy_curve": curve,
        "insight": insight,
        "correlation": correlation,
        "points": points,
    }


class SleepLogListCreateAPIView(generics.ListCreateAPIView):
    """List user sleep logs (paginated) or create a new sleep log."""

    serializer_class = SleepLogSerializer

    def get_queryset(self):
        return SleepLog.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class SleepLogDetailAPIView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update, or delete one of the user's sleep logs."""

    serializer_class = SleepLogSerializer

    def get_queryset(self):
        return SleepLog.objects.filter(user=self.request.user)


class DashboardAPIView(APIView):
    """Return dashboard KPIs, 25-point circadian energy curve, and mood insight."""

    @extend_schema(responses={200: DashboardSerializer})
    def get(self, request):
        summary = build_user_sleep_summary(request.user)
        return Response(
            {
                "sleep_debt_hours": summary["debt"],
                "avg_sleep_7d": summary["avg_sleep_7d"],
                "optimal_bedtime": summary["optimal_bedtime"],
                "target_wake": summary["target_wake"],
                "energy_curve": summary["energy_curve"],
                "insight": summary["insight"],
                "correlation": summary["correlation"],
            }
        )


class EnergyCurveAPIView(APIView):
    """Return the 25-point hourly energy curve for the next 24 hours."""

    @extend_schema(responses={200: EnergyCurveResponseSerializer})
    def get(self, request):
        summary = build_user_sleep_summary(request.user)
        return Response({"curve": summary["energy_curve"]})


class InsightsAPIView(APIView):
    """Return mood vs. sleep debt correlation, insight text, and 7-day averages."""

    @extend_schema(responses={200: InsightsResponseSerializer})
    def get(self, request):
        summary = build_user_sleep_summary(request.user)
        return Response(
            {
                "correlation": summary["correlation"],
                "insight": summary["insight"],
                "weekly": {
                    "avg_sleep": summary["avg_sleep_7d"],
                    "avg_quality": summary["avg_quality"],
                    "avg_mood": summary["avg_mood"],
                    "days_logged": summary["days_logged"],
                },
                "points": summary["points"],
            }
        )


class ScheduleBedtimeAlertAPIView(APIView):
    """Idempotently schedule today's bedtime wind-down alert for the user."""

    @extend_schema(request=None, responses={200: BedtimeAlertSerializer, 201: BedtimeAlertSerializer})
    def post(self, request):
        summary = build_user_sleep_summary(request.user)
        today = timezone.localdate()
        bedtime_naive = datetime.combine(today, summary["optimal_bedtime_time"])
        bedtime_at = timezone.make_aware(bedtime_naive, timezone.get_current_timezone())

        alert, created = BedtimeAlert.objects.get_or_create(
            user=request.user,
            alert_date=today,
            defaults={"bedtime_at": bedtime_at},
        )
        serializer = BedtimeAlertSerializer(alert)
        return Response(
            serializer.data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )
