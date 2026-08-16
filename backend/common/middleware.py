import uuid

import structlog

logger = structlog.get_logger(__name__)


class RequestIDMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        request_id = request.headers.get("X-Request-ID")
        if not request_id:
            request_id = str(uuid.uuid4())

        structlog.contextvars.bind_contextvars(request_id=request_id)
        request.request_id = request_id

        response = self.get_response(request)
        response["X-Request-ID"] = request_id

        structlog.contextvars.unbind_contextvars("request_id")
        return response
