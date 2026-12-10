import uuid
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APIClient, APITestCase
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import UserProfile, UserSession
from accounts.views import RefreshSessionThrottle
from common.telegram import get_otp_reply_markup

User = get_user_model()


class UserModelTests(TestCase):
    def test_create_user_with_uuid(self):
        user = User.objects.create_user(
            username="testuser@example.com",
            password="testpassword123",  # nosec
            email="testuser@example.com",
        )
        self.assertIsNotNone(user.id)
        self.assertIsInstance(user.id, uuid.UUID)
        self.assertEqual(user.email, "testuser@example.com")

    def test_create_superuser(self):
        admin_user = User.objects.create_superuser(
            username="adminuser@example.com",
            password="adminpassword123",  # nosec
            email="adminuser@example.com",
        )
        self.assertTrue(admin_user.is_superuser)
        self.assertTrue(admin_user.is_staff)


class PasswordlessAuthenticationTests(APITestCase):
    def setUp(self):
        from accounts.models import TelegramChat

        cache.delete("otp_ip_attempts:127.0.0.1")
        self.addCleanup(cache.delete, "otp_ip_attempts:127.0.0.1")
        dispatcher = patch("accounts.views.send_telegram_otp", return_value=True)
        dispatcher.start()
        self.addCleanup(dispatcher.stop)

        # Seed TelegramChat mapping for test cases
        TelegramChat.objects.get_or_create(username="valisher_tg", defaults={"chat_id": "123456789"})
        TelegramChat.objects.get_or_create(username="mansur_tg", defaults={"chat_id": "987654321"})

        self.register_url = reverse("register")
        self.verify_url = reverse("verify")
        self.login_url = reverse("login")
        self.logout_url = reverse("logout")
        self.profile_url = reverse("profile")
        self.register_data = {"first_name": "Valisher", "last_name": "Nazarov", "telegram_handle": "valisher_tg"}

    def test_register_creates_inactive_user_and_otp(self):
        response = self.client.post(self.register_url, self.register_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn("message", response.data)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(response.data["telegram_dispatch"], "sent")

        user = User.objects.get(username="valisher_tg")
        self.assertFalse(user.is_active)
        self.assertEqual(user.first_name, "Valisher")
        self.assertEqual(user.last_name, "Nazarov")

        profile = user.profile
        self.assertEqual(profile.telegram_handle, "valisher_tg")
        self.assertIsNotNone(profile.otp_code)
        self.assertIsNotNone(profile.otp_expiry)

    def test_register_duplicate_telegram_handle_fails(self):
        self.client.post(self.register_url, self.register_data, format="json")
        response = self.client.post(self.register_url, self.register_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("telegram_handle", response.data)

    def test_verify_otp_fails_incorrect_code(self):
        self.client.post(self.register_url, self.register_data, format="json")
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": "000000"}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_verify_otp_fails_expired_code(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        profile = user.profile
        profile.otp_expiry = timezone.now() - timezone.timedelta(minutes=1)
        profile.save()

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": profile.otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)

    def test_verify_otp_success_activates_user_and_issues_jwt(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["telegram_handle"], "valisher_tg")

        user.refresh_from_db()
        self.assertTrue(user.is_active)
        self.assertIsNone(user.profile.otp_code)

    def test_verify_otp_without_telegram_handle_is_rejected(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code

        verify_data = {"otp_code": otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(User.objects.get(pk=user.pk).is_active)

    @override_settings(FRONTEND_LOGIN_URL="https://sarhisob.example/login")
    def test_bot_login_button_allows_code_without_typing_handle(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        markup = get_otp_reply_markup(telegram_handle=user.profile.telegram_handle)
        button = markup["inline_keyboard"][0][0]
        ticket = parse_qs(urlsplit(button["url"]).query)["login"][0]
        payload = {"login_ticket": ticket, "otp_code": user.profile.otp_code}
        invalid = self.client.post(self.verify_url, {**payload, "login_ticket": ticket + "x"}, format="json")
        self.assertEqual(invalid.status_code, status.HTTP_400_BAD_REQUEST)
        result = self.client.post(self.verify_url, payload, format="json")
        self.assertEqual(result.status_code, status.HTTP_200_OK)
        self.assertEqual(result.data["user"]["id"], str(user.pk))

    def test_consumed_otp_cannot_be_used_again(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        data = {"telegram_handle": "@Valisher_Tg", "otp_code": user.profile.otp_code}
        self.assertEqual(self.client.post(self.verify_url, data, format="json").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post(self.verify_url, data, format="json").status_code, status.HTTP_400_BAD_REQUEST
        )
        self.assertEqual(user.sessions.count(), 1)

    def test_revoking_rotated_session_invalidates_both_tokens(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        login = self.client.post(
            self.verify_url, {"telegram_handle": "valisher_tg", "otp_code": user.profile.otp_code}, format="json"
        )
        refresh_url = reverse("token_refresh")
        rotated = self.client.post(refresh_url, {"refresh": login.data["refresh"]}, format="json")
        self.assertEqual(rotated.status_code, status.HTTP_200_OK)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {rotated.data['access']}")
        revoked = self.client.post(
            reverse("session_revoke"), {"session_id": str(user.sessions.get().pk)}, format="json"
        )
        self.assertEqual(revoked.status_code, status.HTTP_200_OK)
        self.assertEqual(self.client.get(self.profile_url).status_code, status.HTTP_401_UNAUTHORIZED)
        rejected = self.client.post(refresh_url, {"refresh": rotated.data["refresh"]}, format="json")
        self.assertEqual(rejected.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_cookie_mutations_and_refresh_require_csrf(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        login = self.client.post(
            self.verify_url, {"telegram_handle": "valisher_tg", "otp_code": user.profile.otp_code}, format="json"
        )
        browser = APIClient(enforce_csrf_checks=True)
        browser.cookies.update(login.cookies)
        refresh_url = reverse("token_refresh")
        self.assertEqual(browser.patch(self.profile_url, {"first_name": "New"}).status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(browser.post(refresh_url).status_code, status.HTTP_403_FORBIDDEN)
        csrf = browser.get(reverse("csrf_token")).data["csrfToken"]
        self.assertEqual(browser.post(refresh_url, HTTP_X_CSRFTOKEN=csrf).status_code, status.HTTP_200_OK)
        updated = browser.patch(self.profile_url, {"first_name": "New"}, format="json", HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(updated.status_code, status.HTTP_200_OK)

    def test_login_request_otp_success(self):
        # Register and verify user to make them active
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        user.is_active = True
        user.save()

        # Clear registration OTP
        user.profile.otp_code = None
        user.profile.save()

        login_data = {"telegram_handle": "@Valisher_Tg"}
        response = self.client.post(self.login_url, login_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(response.data["telegram_dispatch"], "sent")

        user.profile.refresh_from_db()
        self.assertIsNotNone(user.profile.otp_code)
        self.assertIsNotNone(user.profile.otp_expiry)

    def test_failed_telegram_dispatch_does_not_leave_a_valid_otp(self):
        self.client.post(self.register_url, self.register_data, format="json")
        with patch("accounts.views.send_telegram_otp", return_value=False):
            response = self.client.post(self.login_url, {"telegram_handle": "valisher_tg"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_502_BAD_GATEWAY)
        self.assertIsNone(User.objects.get(username="valisher_tg").profile.otp_code)

    def test_login_request_otp_unregistered_telegram_handle_fails(self):
        login_data = {"telegram_handle": "unregistered_tg"}
        response = self.client.post(self.login_url, login_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("telegram_handle", response.data)

    def test_login_verify_otp_success(self):
        # Register and activate
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        user.is_active = True
        user.save()

        # Request login OTP
        login_data = {"telegram_handle": "valisher_tg"}
        self.client.post(self.login_url, login_data, format="json")

        user.profile.refresh_from_db()
        otp_code = user.profile.otp_code

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["telegram_handle"], "valisher_tg")

    def test_logout_success(self):
        # Register and verify to get tokens
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]
        refresh_token = res.data["refresh"]

        # Authenticate and logout
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        logout_data = {"refresh": refresh_token}
        response = self.client.post(self.logout_url, logout_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["message"], "Muvaffaqiyatli chiqildi.")

        # Check that the token is blacklisted in metadata database
        from rest_framework_simplejwt.token_blacklist.models import BlacklistedToken

        self.assertTrue(BlacklistedToken.objects.exists())

    def test_logout_invalid_refresh_token_fails(self):
        # Register and verify to become active
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and test login with faulty refresh token
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        logout_data = {"refresh": "invalid_refresh_token_string"}
        response = self.client.post(self.logout_url, logout_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("refresh", response.data)

    def test_logout_unauthenticated_fails(self):
        logout_data = {"refresh": "some_token"}
        response = self.client.post(self.logout_url, logout_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_get_profile_success(self):
        # Register and verify to get authenticated tokens
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and GET profile mapping
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(response.data["first_name"], "Valisher")
        self.assertEqual(response.data["timezone"], "Asia/Tashkent")

    def test_patch_profile_success(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and PATCH profile
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        patch_data = {"first_name": "Valisher-New", "telegram_handle": "valisher_new_tg"}
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["first_name"], "Valisher-New")
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")

        user.refresh_from_db()
        self.assertEqual(user.first_name, "Valisher-New")
        self.assertEqual(user.profile.telegram_handle, "valisher_tg")

    def test_patch_profile_cannot_take_another_users_handle(self):
        # Register and verify two users
        # User 1
        self.client.post(self.register_url, self.register_data, format="json")
        user1 = User.objects.get(username="valisher_tg")
        otp_code1 = user1.profile.otp_code
        res1 = self.client.post(
            self.verify_url, {"telegram_handle": "valisher_tg", "otp_code": otp_code1}, format="json"
        )
        access_token1 = res1.data["access"]

        # User 2
        register_data2 = {"first_name": "Mansur", "last_name": "Karimov", "telegram_handle": "mansur_tg"}
        self.client.post(self.register_url, register_data2, format="json")
        user2 = User.objects.get(username="mansur_tg")
        otp_code2 = user2.profile.otp_code
        self.client.post(self.verify_url, {"telegram_handle": "mansur_tg", "otp_code": otp_code2}, format="json")

        # Authenticate User 1 and try to set handle to mansur_tg
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token1}")
        # A different case used to pass the uniqueness check and break login for the real owner.
        patch_data = {"telegram_handle": "Mansur_TG"}
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(UserProfile.objects.filter(telegram_handle__iexact="mansur_tg").count(), 1)

    def test_profile_endpoint_unauthenticated_fails(self):
        # Try GET
        response_get = self.client.get(self.profile_url)
        self.assertEqual(response_get.status_code, status.HTTP_401_UNAUTHORIZED)

        # Try PATCH
        response_patch = self.client.patch(self.profile_url, {"first_name": "Test"}, format="json")
        self.assertEqual(response_patch.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_patch_profile_timezone_success(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and PATCH profile timezone
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        patch_data = {"timezone": "Asia/Tashkent"}
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["timezone"], "Asia/Tashkent")

        user.refresh_from_db()
        self.assertEqual(user.profile.timezone, "Asia/Tashkent")

    def test_patch_profile_invalid_timezone_fails(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and PATCH profile invalid timezone
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        patch_data = {"timezone": "Invalid/Timezone"}
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("timezone", response.data)

    def test_default_notification_preferences(self):
        # Register user and verify default preferences are all True
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        profile = user.profile
        self.assertTrue(profile.telegram_notifications)
        self.assertTrue(profile.in_app_notifications)
        self.assertTrue(profile.browser_notifications)

    def test_patch_profile_notification_preferences_success(self):
        # Register and verify to get authenticated tokens
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        res = self.client.post(self.verify_url, verify_data, format="json")
        access_token = res.data["access"]

        # Authenticate and PATCH profiles
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        patch_data = {
            "telegram_notifications": False,
            "in_app_notifications": False,
            "browser_notifications": False,
        }
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["telegram_notifications"])
        self.assertFalse(response.data["in_app_notifications"])
        self.assertFalse(response.data["browser_notifications"])

        user.refresh_from_db()
        self.assertFalse(user.profile.telegram_notifications)
        self.assertFalse(user.profile.in_app_notifications)
        self.assertFalse(user.profile.browser_notifications)

    def test_session_created_on_login(self):
        from accounts.models import UserSession

        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code

        # Add custom headers for user agent and IP parsing simulation
        self.client.credentials(HTTP_USER_AGENT="TestBrowser/1.0", HTTP_X_FORWARDED_FOR="192.168.1.1")
        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        # Check if database has recorded UserSession correctly
        self.assertTrue(UserSession.objects.filter(user=user).exists())
        session = UserSession.objects.get(user=user)
        self.assertEqual(session.ip_address, "127.0.0.1")
        self.assertEqual(session.user_agent, "TestBrowser/1.0")
        self.assertTrue(session.is_active)

    def test_list_sessions_returns_active_devices(self):
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        self.client.credentials(HTTP_USER_AGENT="Device-1", HTTP_X_FORWARDED_FOR="192.168.1.10")
        res = self.client.post(self.verify_url, {"telegram_handle": "valisher_tg", "otp_code": otp_code}, format="json")
        access_token = res.data["access"]

        # Call GET sessions list
        self.client.credentials(
            HTTP_AUTHORIZATION=f"Bearer {access_token}", HTTP_USER_AGENT="Device-1", HTTP_X_FORWARDED_FOR="192.168.1.10"
        )
        session_url = reverse("session_list")
        response = self.client.get(session_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["ip_address"], "127.0.0.1")
        self.assertEqual(response.data[0]["user_agent"], "Device-1")
        self.assertTrue(response.data[0]["is_current"])

    def test_revoke_session_blacklists_jwt(self):
        from accounts.models import UserSession

        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        otp_code = user.profile.otp_code
        res = self.client.post(self.verify_url, {"telegram_handle": "valisher_tg", "otp_code": otp_code}, format="json")
        access_token = res.data["access"]

        # Create an artificial second active session
        session2 = UserSession.objects.create(
            user=user,
            refresh_token_id="dummy-jti-token-id-12345",
            ip_address="192.168.1.200",
            user_agent="Device-2",
            is_active=True,
        )

        # Authenticate current user and try to revoke session2
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")
        revoke_url = reverse("session_revoke")
        response = self.client.post(revoke_url, {"session_id": str(session2.id)}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        session2.refresh_from_db()
        self.assertFalse(session2.is_active)


class TelegramLinkLoginTests(APITestCase):
    url = "/api/auth/telegram-login/"

    def setUp(self):
        cache.delete("otp_ip_attempts:127.0.0.1")
        self.user = User.objects.create(username="linkuser", email="linkuser@example.local", is_active=False)
        self.profile = UserProfile.objects.create(
            user=self.user,
            telegram_handle="linkuser",
            otp_code="123456",
            otp_expiry=timezone.now() + timezone.timedelta(minutes=5),
        )

    def test_valid_link_logs_in_once_and_kills_the_code(self):
        token = self.profile.issue_login_token()
        res = self.client.post(self.url, {"token": token}, format="json")
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn("access_token", res.cookies)
        self.assertEqual(res.data["user"]["telegram_handle"], "linkuser")
        self.user.refresh_from_db()
        self.profile.refresh_from_db()
        self.assertTrue(self.user.is_active)
        self.assertIsNone(self.profile.login_token_hash)
        self.assertIsNone(self.profile.otp_code)

        again = self.client.post(self.url, {"token": token}, format="json")
        self.assertEqual(again.status_code, status.HTTP_400_BAD_REQUEST)

    def test_expired_and_wrong_tokens_are_rejected(self):
        token = self.profile.issue_login_token()
        UserProfile.objects.filter(pk=self.profile.pk).update(
            login_token_expiry=timezone.now() - timezone.timedelta(seconds=1)
        )
        self.assertEqual(self.client.post(self.url, {"token": token}, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, {"token": "x" * 43}, format="json").status_code, 400)
        self.assertEqual(self.client.post(self.url, {}, format="json").status_code, 400)

    def test_get_does_not_log_in(self):
        # Telegram fetches links for previews; only an explicit POST may use the token.
        token = self.profile.issue_login_token()
        self.assertEqual(self.client.get(self.url, {"token": token}).status_code, status.HTTP_405_METHOD_NOT_ALLOWED)
        self.profile.refresh_from_db()
        self.assertIsNotNone(self.profile.login_token_hash)

    def test_only_the_hash_is_stored(self):
        token = self.profile.issue_login_token()
        self.profile.refresh_from_db()
        self.assertNotEqual(self.profile.login_token_hash, token)
        self.assertEqual(self.profile.login_token_hash, UserProfile.hash_login_token(token))


class SharedIPRateLimitTests(APITestCase):
    def setUp(self):
        cache.clear()

    # Test settings switch throttling off; turn the per-IP limit back on, with room for a single request.
    @patch.object(AnonRateThrottle, "rate", "1/hour", create=True)
    @patch.object(APIView, "throttle_classes", [AnonRateThrottle])
    def test_token_refresh_and_csrf_do_not_use_up_the_login_limit(self):
        for _ in range(3):
            self.assertEqual(self.client.post(reverse("token_refresh"), {}, format="json").status_code, 401)
            self.assertEqual(self.client.get(reverse("csrf_token")).status_code, 200)

        login = {"telegram_handle": "nobody"}
        self.assertEqual(self.client.post(reverse("login"), login, format="json").status_code, 400)
        self.assertEqual(self.client.post(reverse("login"), login, format="json").status_code, 429)

    def test_token_refresh_is_limited_per_session_not_per_ip(self):
        user = User.objects.create_user(username="refresher", email="refresher@example.local")

        def new_session():
            refresh = RefreshToken.for_user(user)
            session = UserSession.objects.create(user=user, refresh_token_id=refresh["jti"])
            refresh["session_id"] = str(session.id)
            return str(refresh)

        url = reverse("token_refresh")
        with patch.dict(RefreshSessionThrottle.THROTTLE_RATES, {"refresh": "1/hour"}):
            first = self.client.post(url, {"refresh": new_session()}, format="json")
            self.assertEqual(first.status_code, 200)
            again = self.client.post(url, {"refresh": first.data["refresh"]}, format="json")
            self.assertEqual(again.status_code, 429)
            # Another person behind the same IP still refreshes.
            self.assertEqual(self.client.post(url, {"refresh": new_session()}, format="json").status_code, 200)
