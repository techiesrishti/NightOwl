# 🌙 NightOwl — Sleep Debt & Circadian Energy Tracker

NightOwl is a Django 4.2 + Django REST Framework application for tracking nightly sleep, computing cumulative sleep debt, forecasting a 24-hour circadian energy curve using pure-Python math, and scheduling bedtime wind-down email alerts.

## Tech Stack

- **Backend:** Django 4.2, Django REST Framework (TokenAuthentication), `drf-spectacular` (OpenAPI/Swagger), `django-environ`
- **Database:** PostgreSQL (`DATABASE_URL` in `.env`, with SQLite fallback for local development)
- **Frontend:** Django Templates, Bootstrap 5 + Chart.js via CDN (no npm, no React)
- **Math:** Pure Python standard library (`math` and `datetime` only — no NumPy, SciPy, or scikit-learn)

## Setup

1. Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .venv\Scripts\Activate.ps1
   # macOS/Linux
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Configure environment variables:
   ```bash
   cp .env.example .env
   ```
   Update `SECRET_KEY`, `DATABASE_URL` (PostgreSQL connection string), and `EMAIL_*` settings in `.env`.
4. Run migrations and create a superuser:
   ```bash
   python manage.py migrate
   python manage.py createsuperuser
   ```
5. Start the development server:
   ```bash
   python manage.py runserver
   ```

## Running Tests & Checks

```bash
python manage.py check
python manage.py test
python manage.py spectacular --validate
```

## API & Swagger Documentation

All API endpoints under `/api/` require `Authorization: Token <key>` except registration and login:

| Method | Endpoint | Description |
| --- | --- | --- |
| `POST` | `/api/auth/register/` | Register a user and return auth token |
| `POST` | `/api/auth/login/` | Authenticate and return auth token |
| `GET`, `PUT` | `/api/profile/` | Retrieve or update `UserProfile` |
| `GET`, `POST` | `/api/logs/` | List paginated sleep logs or create a new log |
| `GET`, `PUT`, `DELETE` | `/api/logs/{id}/` | Retrieve, update, or delete a sleep log |
| `GET` | `/api/dashboard/` | Sleep debt, 7-day average, optimal bedtime, 25-point curve, insight |
| `GET` | `/api/energy-curve/` | 25-point hourly energy curve |
| `GET` | `/api/insights/` | Pearson correlation, insight text, weekly summary |
| `POST` | `/api/alerts/schedule/` | Idempotently schedule today's `BedtimeAlert` |
| `GET` | `/api/schema/` | OpenAPI 3 schema (JSON/YAML) |
| `GET` | `/api/docs/` | Interactive Swagger UI |

## Cron Automation

Run `send_bedtime_alerts` every 5 minutes and `send_weekly_report` every Sunday evening:

```cron
# Send bedtime wind-down alerts due within the next 5 minutes
*/5 * * * * cd /path/to/NightOwl && /path/to/NightOwl/.venv/bin/python manage.py send_bedtime_alerts >> /var/log/nightowl_alerts.log 2>&1

# Send weekly sleep debt and mood summary every Sunday at 20:00
0 20 * * 0 cd /path/to/NightOwl && /path/to/NightOwl/.venv/bin/python manage.py send_weekly_report >> /var/log/nightowl_weekly.log 2>&1
```

## Mathematical Model (`apps/sleep/services/sleep_math.py`)

NightOwl implements a pure-Python **Two-Process Model of Sleep Regulation** (Borbély):

1. **Cumulative Sleep Debt (`compute_sleep_debt`)**:
   Logs are processed chronologically (`log_date` ascending) relative to `ideal_sleep` (default `8.0` hours):
   - Deficit nights (`slept < ideal_sleep`) add `ideal_sleep - slept` to cumulative debt.
   - Surplus nights (`slept > ideal_sleep`) reduce accumulated debt by 10% (`debt = max(0, debt * 0.9)`), floored at `0.0`.

2. **Homeostatic Sleep Drive — Process S (`process_s`)**:
   $$S(h, d) = \min\!\left(1,\; 1 - e^{-h/18} + \frac{d}{24} \cdot 0.3\right)$$
   where $h$ is hours awake since `target_wake` and $d$ is accumulated sleep debt (hours).

3. **Circadian Alerting Signal — Process C (`process_c`)**:
   $$C(h) = 0.5 \sin\!\left(\frac{2\pi(h - 8)}{24}\right) + 0.2 \sin\!\left(\frac{4\pi(h - 8)}{24}\right)$$
   captures the primary 24-hour rhythm and secondary afternoon/evening harmonic.

4. **24-Hour Energy Curve (`energy_curve`)**:
   Evaluated at 25 hourly points ($t = 0, 1, \dots, 24$ hours from `now`):
   $$\text{Energy} = \max\!\big(0,\; \min\!\big(100,\; \operatorname{round}((C - S + 1) \cdot 50)\big)\big)$$

5. **Optimal Bedtime (`optimal_bedtime`)**:
   $$\text{Bedtime} = \text{target\_wake} - \left(8 + \min\!\left(\frac{d}{2},\; 2\right)\right)$$
   rounded to the nearest 15-minute interval.

6. **Mood vs. Sleep Debt Correlation (`pearson` & `mood_vs_debt_insight`)**:
   Computes the exact sample Pearson correlation coefficient $r \in [-1, 1]$ between running sleep debt and logged mood ratings (`1–5`) and generates a plain-English summary.
