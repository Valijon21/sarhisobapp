from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView

from accounts.views import (
    FrontendLogView,
    LoginRequestView,
    LogoutView,
    PasswordResetRequestView,
    RegisterView,
    UserProfileView,
    UserSessionListView,
    UserSessionRevokeView,
    VerifyOTPView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("verify/", VerifyOTPView.as_view(), name="verify"),
    path("login/", LoginRequestView.as_view(), name="login"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("password-reset/", PasswordResetRequestView.as_view(), name="password_reset"),
    path("profile/", UserProfileView.as_view(), name="profile"),
    path("sessions/", UserSessionListView.as_view(), name="session_list"),
    path("sessions/revoke/", UserSessionRevokeView.as_view(), name="session_revoke"),
    path("token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("logs/", FrontendLogView.as_view(), name="frontend_logs"),
]
