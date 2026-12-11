from django.urls import path

from .views import (
    DashboardAPIView,
    EnergyCurveAPIView,
    InsightsAPIView,
    ScheduleBedtimeAlertAPIView,
    SleepLogDetailAPIView,
    SleepLogListCreateAPIView,
)

urlpatterns = [
    path("logs/", SleepLogListCreateAPIView.as_view(), name="api-logs-list"),
    path("logs/<int:pk>/", SleepLogDetailAPIView.as_view(), name="api-logs-detail"),
    path("dashboard/", DashboardAPIView.as_view(), name="api-dashboard"),
    path("energy-curve/", EnergyCurveAPIView.as_view(), name="api-energy-curve"),
    path("insights/", InsightsAPIView.as_view(), name="api-insights"),
    path("alerts/schedule/", ScheduleBedtimeAlertAPIView.as_view(), name="api-alerts-schedule"),
]
