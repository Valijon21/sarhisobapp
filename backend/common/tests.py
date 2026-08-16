import uuid

from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from rest_framework import exceptions, status
from rest_framework.request import Request

from common.exceptions import global_exception_handler
from common.middleware import RequestIDMiddleware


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
