import uuid

from django.http import HttpResponse
from django.test import RequestFactory, TestCase, override_settings
from rest_framework import exceptions, status
from rest_framework.request import Request

from common.exceptions import global_exception_handler
from common.middleware import RequestIDMiddleware
from common.telegram import get_bot_login_response, get_otp_reply_markup


class TelegramLoginMarkupTests(TestCase):
    @override_settings(FRONTEND_LOGIN_URL="http://127.0.0.1:3000/login")
    def test_local_login_does_not_create_a_telegram_url_button(self):
        self.assertEqual(get_otp_reply_markup(include_renew=False), {"inline_keyboard": []})
        self.assertEqual(get_otp_reply_markup()["inline_keyboard"][0][0]["callback_data"], "renew_otp")

    @override_settings(FRONTEND_LOGIN_URL="http://127.0.0.1:3000/login")
    def test_local_bot_reply_contains_copyable_signed_login_url(self):
        text, markup = get_bot_login_response("123456", "local_user")
        self.assertIn("<code>123456</code>", text)
        self.assertIn("<code>http://127.0.0.1:3000/login?login=", text)
        self.assertNotIn("url", markup["inline_keyboard"][0][0])


class RequestIDMiddlewareTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = RequestIDMiddleware(lambda _: HttpResponse("OK"))

    def test_generates_new_request_id(self):
        request = self.factory.get("/")
        response = self.middleware(request)
        self.assertIn("X-Request-ID", response)
        request_id = response["X-Request-ID"]
        self.assertIsNotNone(request_id)
        # Verify it is a valid UUID
        uuid.UUID(request_id)

    def test_reuses_existing_request_id(self):
        incoming_id = str(uuid.uuid4())
        request = self.factory.get("/", HTTP_X_REQUEST_ID=incoming_id)
        response = self.middleware(request)
        self.assertEqual(response["X-Request-ID"], incoming_id)


class GlobalExceptionHandlerTests(TestCase):
    def setUp(self):
        self.factory = RequestFactory()

    def test_handles_drf_exceptions(self):
        exc = exceptions.ValidationError(detail="Invalid parameters.")
        django_request = self.factory.post("/")
        # Wrap django request in DRF request views context
        drf_request = Request(django_request)
        context = {"request": drf_request}

        response = global_exception_handler(exc, context)
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"]["code"], "invalid")
        self.assertEqual(response.data["error"]["message"], "Invalid parameters.")
        self.assertIn("request_id", response.data["error"])

    def test_handles_non_drf_exceptions_as_500(self):
        exc = RuntimeError("Database timeout.")
        django_request = self.factory.get("/")
        drf_request = Request(django_request)
        context = {"request": drf_request}

        response = global_exception_handler(exc, context)
        self.assertIsNotNone(response)
        self.assertEqual(response.status_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        self.assertIn("error", response.data)
        self.assertEqual(response.data["error"]["code"], "server_error")
        self.assertIn("contact support", response.data["error"]["message"].lower())
        self.assertIn("request_id", response.data["error"])


class TelegramLoginButtonTests(TestCase):
    @override_settings(FRONTEND_LOGIN_URL="https://sarhisob.uz/login")
    def test_public_https_link_becomes_a_login_button_carrying_the_token(self):
        text, markup = get_bot_login_response("123456", "valijon", "tok123")
        button = markup["inline_keyboard"][0][0]
        self.assertEqual(button["text"], "🔐 Saytga kirish")
        self.assertIn("token=tok123", button["url"])
        self.assertIn("123456", text)  # the code stays as a fallback

    @override_settings(FRONTEND_LOGIN_URL="http://localhost:3000/login")
    def test_localhost_keeps_the_link_as_text(self):
        text, markup = get_bot_login_response("123456", "valijon", "tok123")
        self.assertNotIn("url", markup["inline_keyboard"][0][0])
        self.assertIn("token=tok123", text)
