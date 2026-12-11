from rest_framework import serializers

from .models import BedtimeAlert, SleepLog


class SleepLogSerializer(serializers.ModelSerializer):
    class Meta:
        model = SleepLog
        fields = (
            "id",
            "log_date",
            "bedtime",
            "wake_time",
            "slept_hours",
            "quality",
            "mood",
            "notes",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "slept_hours", "created_at", "updated_at")

    def validate(self, attrs):
        request = self.context.get("request")
        log_date = attrs.get("log_date")
        if request and request.user.is_authenticated and log_date is not None:
            qs = SleepLog.objects.filter(user=request.user, log_date=log_date)
            if self.instance is not None:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise serializers.ValidationError(
                    {"log_date": "A sleep log for this date already exists."}
                )
        return attrs


class BedtimeAlertSerializer(serializers.ModelSerializer):
    class Meta:
        model = BedtimeAlert
        fields = ("id", "alert_date", "bedtime_at", "sent", "sent_at")
        read_only_fields = ("id", "alert_date", "bedtime_at", "sent", "sent_at")


class EnergyPointSerializer(serializers.Serializer):
    hour = serializers.CharField()
    timestamp = serializers.CharField()
    energy = serializers.IntegerField()
    process_s = serializers.FloatField()
    process_c = serializers.FloatField()


class DashboardSerializer(serializers.Serializer):
    sleep_debt_hours = serializers.FloatField()
    avg_sleep_7d = serializers.FloatField()
    optimal_bedtime = serializers.CharField()
    target_wake = serializers.CharField()
    energy_curve = EnergyPointSerializer(many=True)
    insight = serializers.CharField()
    correlation = serializers.FloatField(allow_null=True)


class EnergyCurveResponseSerializer(serializers.Serializer):
    curve = EnergyPointSerializer(many=True)


class WeeklyStatsSerializer(serializers.Serializer):
    avg_sleep = serializers.FloatField()
    avg_quality = serializers.FloatField()
    avg_mood = serializers.FloatField()
    days_logged = serializers.IntegerField()


class DebtMoodPointSerializer(serializers.Serializer):
    date = serializers.CharField()
    debt = serializers.FloatField()
    mood = serializers.IntegerField()
    slept_hours = serializers.FloatField()


class InsightsResponseSerializer(serializers.Serializer):
    correlation = serializers.FloatField(allow_null=True)
    insight = serializers.CharField()
    weekly = WeeklyStatsSerializer()
    points = DebtMoodPointSerializer(many=True)
