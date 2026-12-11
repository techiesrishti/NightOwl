from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from apps.sleep.models import BedtimeAlert, SleepLog

User = get_user_model()


class NightOwlAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="owluser",
            email="owl@example.com",
            password="StrongPassword123!",
        )
        self.token, _ = Token.objects.get_or_create(user=self.user)

    def _auth(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def test_dashboard_requires_authentication(self):
        response = self.client.get("/api/dashboard/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_register_and_login(self):
        reg_resp = self.client.post(
            "/api/auth/register/",
            {
                "username": "newowl",
                "email": "newowl@example.com",
                "password": "StrongPassword123!",
            },
            format="json",
        )
        self.assertEqual(reg_resp.status_code, status.HTTP_201_CREATED)
        self.assertIn("token", reg_resp.data)

        login_resp = self.client.post(
            "/api/auth/login/",
            {"username": "newowl", "password": "StrongPassword123!"},
            format="json",
        )
        self.assertEqual(login_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(login_resp.data["token"], reg_resp.data["token"])

    def test_profile_get_and_put(self):
        self._auth()
        get_resp = self.client.get("/api/profile/")
        self.assertEqual(get_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(get_resp.data["ideal_sleep"], 8.0)

        put_resp = self.client.put(
            "/api/profile/",
            {
                "email": "updated@example.com",
                "target_wake": "06:30:00",
                "chronotype": "early",
                "ideal_sleep": 7.5,
                "email_alerts": False,
            },
            format="json",
        )
        self.assertEqual(put_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(put_resp.data["chronotype"], "early")
        self.assertEqual(put_resp.data["ideal_sleep"], 7.5)

    def test_create_and_manage_sleep_log(self):
        self._auth()
        today = timezone.localdate().isoformat()
        create_resp = self.client.post(
            "/api/logs/",
            {
                "log_date": today,
                "bedtime": "23:30:00",
                "wake_time": "06:30:00",
                "quality": 4,
                "mood": 3,
                "notes": "Slept okay",
            },
            format="json",
        )
        self.assertEqual(create_resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(create_resp.data["slept_hours"], 7.0)
        log_id = create_resp.data["id"]

        list_resp = self.client.get("/api/logs/")
        self.assertEqual(list_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(list_resp.data["count"], 1)

        update_resp = self.client.put(
            f"/api/logs/{log_id}/",
            {
                "log_date": today,
                "bedtime": "23:00:00",
                "wake_time": "07:00:00",
                "quality": 5,
                "mood": 5,
                "notes": "Updated",
            },
            format="json",
        )
        self.assertEqual(update_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(update_resp.data["slept_hours"], 8.0)

        delete_resp = self.client.delete(f"/api/logs/{log_id}/")
        self.assertEqual(delete_resp.status_code, status.HTTP_204_NO_CONTENT)
        self.assertEqual(SleepLog.objects.filter(user=self.user).count(), 0)

    def test_dashboard_has_all_keys_and_energy_curve(self):
        self._auth()
        today = timezone.localdate()
        self.client.post(
            "/api/logs/",
            {
                "log_date": today.isoformat(),
                "bedtime": "00:00:00",
                "wake_time": "06:00:00",
                "quality": 3,
                "mood": 3,
            },
            format="json",
        )
        resp = self.client.get("/api/dashboard/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        expected_keys = {
            "sleep_debt_hours",
            "avg_sleep_7d",
            "optimal_bedtime",
            "target_wake",
            "energy_curve",
            "insight",
            "correlation",
        }
        self.assertTrue(expected_keys.issubset(resp.data.keys()))
        self.assertEqual(len(resp.data["energy_curve"]), 25)
        self.assertEqual(resp.data["sleep_debt_hours"], 2.0)

        curve_resp = self.client.get("/api/energy-curve/")
        self.assertEqual(curve_resp.status_code, status.HTTP_200_OK)
        self.assertEqual(len(curve_resp.data["curve"]), 25)

        insights_resp = self.client.get("/api/insights/")
        self.assertEqual(insights_resp.status_code, status.HTTP_200_OK)
        self.assertIn("weekly", insights_resp.data)
        self.assertEqual(insights_resp.data["weekly"]["days_logged"], 1)

    def test_schedule_alert_idempotent(self):
        self._auth()
        first = self.client.post("/api/alerts/schedule/", format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        second = self.client.post("/api/alerts/schedule/", format="json")
        self.assertEqual(second.status_code, status.HTTP_200_OK)
        self.assertEqual(first.data["id"], second.data["id"])
        self.assertEqual(BedtimeAlert.objects.filter(user=self.user).count(), 1)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_management_commands_send_emails(self):
        now = timezone.now()
        alert = BedtimeAlert.objects.create(
            user=self.user,
            alert_date=timezone.localdate(),
            bedtime_at=now + timedelta(minutes=2),
        )
        call_command("send_bedtime_alerts")
        alert.refresh_from_db()
        self.assertTrue(alert.sent)
        self.assertIsNotNone(alert.sent_at)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].subject, "🌙 Time to wind down")

        call_command("send_weekly_report")
        self.assertEqual(len(mail.outbox), 2)

    def test_openapi_schema_endpoint(self):
        self._auth()
        resp = self.client.get("/api/schema/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
