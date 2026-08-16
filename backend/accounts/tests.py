import uuid

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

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

        # Seed TelegramChat mapping for test cases
        TelegramChat.objects.get_or_create(username="valisher_tg", defaults={"chat_id": "123456789"})
        TelegramChat.objects.get_or_create(username="mansur_tg", defaults={"chat_id": "987654321"})

        self.register_url = reverse("register")
        self.verify_url = reverse("verify")
        self.login_url = reverse("login")
        self.logout_url = reverse("logout")
        self.password_reset_url = reverse("password_reset")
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

    def test_login_request_otp_success(self):
        # Register and verify user to make them active
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        user.is_active = True
        user.save()

        # Clear registration OTP
        user.profile.otp_code = None
        user.profile.save()

        login_data = {"telegram_handle": "valisher_tg"}
        response = self.client.post(self.login_url, login_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(response.data["telegram_dispatch"], "sent")

        user.profile.refresh_from_db()
        self.assertIsNotNone(user.profile.otp_code)
        self.assertIsNotNone(user.profile.otp_expiry)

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

    def test_password_reset_request_success(self):
        # Register and verify to become active
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        user.is_active = True
        user.save()

        # Clear old OTP
        user.profile.otp_code = None
        user.profile.save()

        reset_data = {"telegram_handle": "valisher_tg"}
        response = self.client.post(self.password_reset_url, reset_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["telegram_handle"], "valisher_tg")
        self.assertEqual(response.data["telegram_dispatch"], "sent")

        user.profile.refresh_from_db()
        self.assertIsNotNone(user.profile.otp_code)
        self.assertIsNotNone(user.profile.otp_expiry)

    def test_password_reset_request_unregistered_telegram_handle_fails(self):
        reset_data = {"telegram_handle": "unregistered_tg"}
        response = self.client.post(self.password_reset_url, reset_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("telegram_handle", response.data)

    def test_password_reset_verify_success(self):
        # Register and activate
        self.client.post(self.register_url, self.register_data, format="json")
        user = User.objects.get(username="valisher_tg")
        user.is_active = True
        user.save()

        # Request password reset
        reset_data = {"telegram_handle": "valisher_tg"}
        self.client.post(self.password_reset_url, reset_data, format="json")

        user.profile.refresh_from_db()
        otp_code = user.profile.otp_code

        verify_data = {"telegram_handle": "valisher_tg", "otp_code": otp_code}
        response = self.client.post(self.verify_url, verify_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("access", response.data)
        self.assertIn("refresh", response.data)
        self.assertEqual(response.data["user"]["telegram_handle"], "valisher_tg")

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
        self.assertEqual(response.data["timezone"], "UTC")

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
        self.assertEqual(response.data["telegram_handle"], "valisher_new_tg")

        user.refresh_from_db()
        self.assertEqual(user.first_name, "Valisher-New")
        self.assertEqual(user.profile.telegram_handle, "valisher_new_tg")

    def test_patch_profile_duplicate_telegram_handle_fails(self):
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
        patch_data = {"telegram_handle": "mansur_tg"}
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("telegram_handle", response.data)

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
        self.assertTrue(profile.email_notifications)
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
            "email_notifications": False,
            "telegram_notifications": False,
            "in_app_notifications": False,
            "browser_notifications": False,
        }
        response = self.client.patch(self.profile_url, patch_data, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["email_notifications"])
        self.assertFalse(response.data["telegram_notifications"])
        self.assertFalse(response.data["in_app_notifications"])
        self.assertFalse(response.data["browser_notifications"])

        user.refresh_from_db()
        self.assertFalse(user.profile.email_notifications)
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
        self.assertEqual(session.ip_address, "192.168.1.1")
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
        self.assertEqual(response.data[0]["ip_address"], "192.168.1.10")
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
