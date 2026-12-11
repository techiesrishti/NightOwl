from django.urls import path

from .views import (
    dashboard_view,
    insights_view,
    log_create_view,
    log_delete_view,
    log_edit_view,
    login_view,
    logout_view,
    logs_list_view,
    profile_view,
    register_view,
)

urlpatterns = [
    path("", dashboard_view, name="dashboard"),
    path("register/", register_view, name="register"),
    path("login/", login_view, name="login"),
    path("logout/", logout_view, name="logout"),
    path("logs/", logs_list_view, name="logs-list"),
    path("logs/new/", log_create_view, name="log-create"),
    path("logs/<int:pk>/edit/", log_edit_view, name="log-edit"),
    path("logs/<int:pk>/delete/", log_delete_view, name="log-delete"),
    path("profile/", profile_view, name="profile"),
    path("insights/", insights_view, name="insights"),
]
