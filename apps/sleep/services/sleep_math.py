"""Pure-Python circadian and sleep debt calculations (math + datetime only)."""

import datetime
import math


def _sort_logs_chronologically(logs):
    log_list = list(logs)
    if not log_list:
        return log_list
    if hasattr(log_list[0], "log_date"):
        return sorted(log_list, key=lambda item: item.log_date)
    if isinstance(log_list[0], dict) and "log_date" in log_list[0]:
        return sorted(log_list, key=lambda item: item["log_date"])
    return log_list


def _get_attr(item, key):
    if isinstance(item, dict):
        return item[key]
    return getattr(item, key)


def compute_sleep_debt(logs, ideal_sleep=8.0):
    """Compute cumulative sleep debt in hours from chronological sleep logs.

    Each night shorter than `ideal_sleep` adds its deficit.
    Each night longer than `ideal_sleep` (surplus) reduces accumulated debt by 10%,
    floored at 0.0 hours.
    """
    debt = 0.0
    for log in _sort_logs_chronologically(logs):
        slept = float(_get_attr(log, "slept_hours"))
        delta = float(ideal_sleep) - slept
        if delta > 0.0:
            debt += delta
        elif delta < 0.0:
            debt = max(0.0, debt * 0.9)
    return round(max(0.0, debt), 2)


def process_s(hours_awake, debt):
    """Homeostatic sleep pressure Process S in [0, 1]."""
    h = max(0.0, float(hours_awake))
    d = max(0.0, float(debt))
    return min(1.0, 1.0 - math.exp(-h / 18.0) + (d / 24.0) * 0.3)


def process_c(hour):
    """Two-harmonic circadian alerting signal Process C for hour of day."""
    h = float(hour)
    return 0.5 * math.sin(2.0 * math.pi * (h - 8.0) / 24.0) + 0.2 * math.sin(
        4.0 * math.pi * (h - 8.0) / 24.0
    )


def energy_curve(now, debt, target_wake=None):
    """Generate a 25-point hourly energy curve starting at `now` (0..24h ahead)."""
    wake_time = target_wake if target_wake is not None else datetime.time(7, 0)
    wake_hour = wake_time.hour + wake_time.minute / 60.0

    points = []
    for offset in range(25):
        point_dt = now + datetime.timedelta(hours=offset)
        hour_of_day = point_dt.hour + point_dt.minute / 60.0
        hours_awake = (hour_of_day - wake_hour) % 24.0
        s_val = process_s(hours_awake, debt)
        c_val = process_c(hour_of_day)
        energy = max(0, min(100, round((c_val - s_val + 1.0) * 50.0)))
        points.append(
            {
                "hour": point_dt.strftime("%H:%M"),
                "timestamp": point_dt.isoformat(),
                "energy": energy,
                "process_s": round(s_val, 4),
                "process_c": round(c_val, 4),
            }
        )
    return points


def optimal_bedtime(target_wake, debt, ideal_sleep=8.0):
    """Calculate optimal bedtime rounded to the nearest 15 minutes."""
    needed_hours = float(ideal_sleep) + min(max(0.0, float(debt)) / 2.0, 2.0)
    anchor_wake = datetime.datetime.combine(datetime.date(2000, 1, 2), target_wake)
    raw_bed = anchor_wake - datetime.timedelta(hours=needed_hours)
    total_minutes = raw_bed.hour * 60 + raw_bed.minute + raw_bed.second / 60.0
    rounded_minutes = int(round(total_minutes / 15.0) * 15) % (24 * 60)
    return datetime.time(hour=rounded_minutes // 60, minute=rounded_minutes % 60)


def pearson(xs, ys):
    """Compute Pearson correlation coefficient for two numeric sequences."""
    if len(xs) != len(ys) or len(xs) < 2:
        return None
    n = len(xs)
    mean_x = sum(xs) / n
    mean_y = sum(ys) / n
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    denom_x = math.sqrt(sum((x - mean_x) ** 2 for x in xs))
    denom_y = math.sqrt(sum((y - mean_y) ** 2 for y in ys))
    if denom_x == 0.0 or denom_y == 0.0:
        return None
    corr = numerator / (denom_x * denom_y)
    return round(max(-1.0, min(1.0, corr)), 4)


def mood_vs_debt_insight(logs, ideal_sleep=8.0):
    """Compute running debt vs mood correlation and a human-readable insight."""
    ordered = _sort_logs_chronologically(logs)
    if len(ordered) < 3:
        return (
            "Log at least 3 nights of sleep to uncover how sleep debt affects your mood.",
            None,
        )

    debts = []
    moods = []
    running_debt = 0.0
    for log in ordered:
        slept = float(_get_attr(log, "slept_hours"))
        delta = float(ideal_sleep) - slept
        if delta > 0.0:
            running_debt += delta
        elif delta < 0.0:
            running_debt = max(0.0, running_debt * 0.9)
        debts.append(round(running_debt, 2))
        moods.append(float(_get_attr(log, "mood")))

    corr = pearson(debts, moods)
    if corr is None:
        return (
            "Keep logging varied nights and moods to measure your mood vs. sleep debt trend.",
            None,
        )

    if corr <= -0.5:
        insight = (
            f"Strong negative correlation (r = {corr:.2f}): "
            "higher sleep debt noticeably lowers your next-day mood."
        )
    elif corr <= -0.2:
        insight = (
            f"Moderate negative correlation (r = {corr:.2f}): "
            "accumulated sleep debt tends to dip your mood."
        )
    elif corr >= 0.2:
        insight = (
            f"Positive correlation (r = {corr:.2f}): "
            "your mood has remained steady or upbeat despite debt fluctuations."
        )
    else:
        insight = (
            f"Weak correlation (r = {corr:.2f}): "
            "your mood shows little linear sensitivity to recent sleep debt."
        )
    return insight, corr
