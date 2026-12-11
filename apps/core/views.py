import json

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from rest_framework.authtoken.models import Token

from apps.accounts.forms import RegisterForm, UserProfileForm
from apps.accounts.models import UserProfile
from apps.sleep.forms import SleepLogForm
from apps.sleep.models import SleepLog
from apps.sleep.views import build_user_sleep_summary


def register_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            UserProfile.objects.get_or_create(user=user)
            Token.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, "Welcome to NightOwl! Your account is ready.")
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(request, "register.html", {"form": form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect("dashboard")

    error = None
    if request.method == "POST":
        username = request.POST.get("username", "").strip()
        password = request.POST.get("password", "")
        user = authenticate(request, username=username, password=password)
        if user is not None:
            login(request, user)
            Token.objects.get_or_create(user=user)
            return redirect("dashboard")
        error = "Invalid username or password."

    return render(request, "login.html", {"error": error})


def logout_view(request):
    logout(request)
    return redirect("login")


@login_required
def dashboard_view(request):
    summary = build_user_sleep_summary(request.user)
    token, _ = Token.objects.get_or_create(user=request.user)
    return render(
        request,
        "dashboard.html",
        {
            "summary": summary,
            "api_token": token.key,
            "initial_curve_json": json.dumps(summary["energy_curve"]),
        },
    )


@login_required
def logs_list_view(request):
    logs = SleepLog.objects.filter(user=request.user)
    return render(request, "logs_list.html", {"logs": logs})


@login_required
def log_create_view(request):
    if request.method == "POST":
        form = SleepLogForm(request.POST, user=request.user)
        if form.is_valid():
            log = form.save(commit=False)
            log.user = request.user
            log.save()
            messages.success(request, f"Logged {log.slept_hours}h for {log.log_date}.")
            return redirect("logs-list")
    else:
        form = SleepLogForm(user=request.user)
    return render(request, "log_form.html", {"form": form, "is_edit": False})


@login_required
def log_edit_view(request, pk):
    log = get_object_or_404(SleepLog, pk=pk, user=request.user)
    if request.method == "POST":
        form = SleepLogForm(request.POST, instance=log, user=request.user)
        if form.is_valid():
            updated = form.save()
            messages.success(request, f"Updated log for {updated.log_date}.")
            return redirect("logs-list")
    else:
        form = SleepLogForm(instance=log, user=request.user)
    return render(request, "log_form.html", {"form": form, "is_edit": True, "log": log})


@login_required
def log_delete_view(request, pk):
    log = get_object_or_404(SleepLog, pk=pk, user=request.user)
    if request.method == "POST":
        log.delete()
        messages.info(request, "Sleep log deleted.")
    return redirect("logs-list")


@login_required
def profile_view(request):
    profile, _ = UserProfile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = UserProfileForm(request.POST, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile preferences saved.")
            return redirect("profile")
    else:
        form = UserProfileForm(instance=profile)
    return render(request, "profile.html", {"form": form})


@login_required
def insights_view(request):
    summary = build_user_sleep_summary(request.user)
    scatter_points = [{"x": pt["debt"], "y": pt["mood"], "date": pt["date"]} for pt in summary["points"]]
    return render(
        request,
        "insights.html",
        {
            "summary": summary,
            "scatter_points_json": json.dumps(scatter_points),
        },
    )
