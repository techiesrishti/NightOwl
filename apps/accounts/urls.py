from django.urls import path

from .views import LoginAPIView, RegisterAPIView, UserProfileAPIView

urlpatterns = [
    path("auth/register/", RegisterAPIView.as_view(), name="api-register"),
    path("auth/login/", LoginAPIView.as_view(), name="api-login"),
    path("profile/", UserProfileAPIView.as_view(), name="api-profile"),
]
