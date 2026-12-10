from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework_simplejwt.settings import api_settings

from accounts.models import UserSession


def enforce_cookie_csrf(request):
    SessionAuthentication().enforce_csrf(request)


def get_token_session(token, sessions):
    session_id = token.get("session_id")
    if not session_id:
        raise AuthenticationFailed("Sessiya yaroqsiz. Qayta tizimga kiring.")
    session = sessions.filter(pk=session_id, user_id=token[api_settings.USER_ID_CLAIM], is_active=True).first()
    if session is None:
        raise AuthenticationFailed("Sessiya bekor qilingan. Qayta tizimga kiring.")
    return session


class JWTCookieAuthentication(JWTAuthentication):
    """Authenticate with an explicit bearer token or a CSRF-protected cookie."""

    def authenticate(self, request):
        header = self.get_header(request)
        bearer = self.get_raw_token(header) if header is not None else None
        raw_token = bearer or request.COOKIES.get("access_token")
        if raw_token is None:
            return None

        validated_token = self.get_validated_token(raw_token)
        user = self.get_user(validated_token)
        get_token_session(validated_token, UserSession.objects)
        if bearer is None:
            enforce_cookie_csrf(request)
        return user, validated_token
