import datetime
from types import SimpleNamespace

from django.test import SimpleTestCase

from apps.sleep.services.sleep_math import (
    compute_sleep_debt,
    energy_curve,
    mood_vs_debt_insight,
    optimal_bedtime,
    pearson,
    process_c,
    process_s,
)


class SleepMathTests(SimpleTestCase):
    def test_debt_accumulation_and_floor(self):
        logs = [
            SimpleNamespace(log_date=datetime.date(2026, 1, 1), slept_hours=6.5, mood=3),
            SimpleNamespace(log_date=datetime.date(2026, 1, 2), slept_hours=7.0, mood=3),
        ]
        # Deficits: 1.5 + 1.0 = 2.5h
        self.assertEqual(compute_sleep_debt(logs), 2.5)

        # Surplus on empty debt stays floored at 0
        surplus_only = [
            SimpleNamespace(log_date=datetime.date(2026, 1, 1), slept_hours=10.0, mood=5),
        ]
        self.assertEqual(compute_sleep_debt(surplus_only), 0.0)

    def test_surplus_reduces_debt(self):
        logs = [
            SimpleNamespace(log_date=datetime.date(2026, 1, 1), slept_hours=6.0, mood=3),
            SimpleNamespace(log_date=datetime.date(2026, 1, 2), slept_hours=6.0, mood=2),
            SimpleNamespace(log_date=datetime.date(2026, 1, 3), slept_hours=9.5, mood=4),
        ]
        # 2.0 + 2.0 = 4.0, then surplus reduces debt by 10% -> 3.6
        debt = compute_sleep_debt(logs)
        self.assertLess(debt, 4.0)
        self.assertEqual(debt, 3.6)

    def test_energy_curve_range_and_25_points(self):
        now = datetime.datetime(2026, 1, 1, 8, 0, tzinfo=datetime.timezone.utc)
        for debt in (0.0, 4.0, 12.0):
            curve = energy_curve(now, debt)
            self.assertEqual(len(curve), 25)
            for point in curve:
                self.assertGreaterEqual(point["energy"], 0)
                self.assertLessEqual(point["energy"], 100)
                self.assertIn("hour", point)
                self.assertIn("energy", point)

    def test_process_s_and_process_c_bounds(self):
        self.assertGreaterEqual(process_s(0, 0), 0.0)
        self.assertLessEqual(process_s(48, 24), 1.0)
        self.assertAlmostEqual(process_c(8), 0.0, places=6)

    def test_optimal_bedtime_rounding(self):
        target_wake = datetime.time(7, 0)
        # debt=0 -> 8h needed -> 23:00
        self.assertEqual(optimal_bedtime(target_wake, 0.0), datetime.time(23, 0))
        # debt=2 -> 9h needed -> 22:00
        self.assertEqual(optimal_bedtime(target_wake, 2.0), datetime.time(22, 0))
        # debt=10 -> capped at +2h -> 10h needed -> 21:00
        self.assertEqual(optimal_bedtime(target_wake, 10.0), datetime.time(21, 0))
        # debt=1.3 -> 8.65h (8h39m) needed -> 22:21 -> rounds to 22:15
        self.assertEqual(optimal_bedtime(target_wake, 1.3), datetime.time(22, 15))
        # debt=1.2 -> 8.6h (8h36m) needed -> 22:24 -> rounds to 22:30
        self.assertEqual(optimal_bedtime(target_wake, 1.2), datetime.time(22, 30))

    def test_pearson_known_values(self):
        self.assertAlmostEqual(pearson([1, 2, 3, 4], [2, 4, 6, 8]), 1.0, places=4)
        self.assertAlmostEqual(pearson([1, 2, 3, 4], [8, 6, 4, 2]), -1.0, places=4)
        self.assertIsNone(pearson([1, 1, 1], [1, 2, 3]))
        self.assertIsNone(pearson([1], [2]))

    def test_mood_vs_debt_insight(self):
        logs = [
            SimpleNamespace(log_date=datetime.date(2026, 1, 1), slept_hours=7.5, mood=5),
            SimpleNamespace(log_date=datetime.date(2026, 1, 2), slept_hours=6.5, mood=4),
            SimpleNamespace(log_date=datetime.date(2026, 1, 3), slept_hours=5.5, mood=2),
            SimpleNamespace(log_date=datetime.date(2026, 1, 4), slept_hours=5.0, mood=1),
        ]
        insight, corr = mood_vs_debt_insight(logs)
        self.assertIsInstance(insight, str)
        self.assertIsNotNone(corr)
        self.assertLess(corr, -0.5)
