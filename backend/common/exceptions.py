import structlog
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = structlog.get_logger(__name__)


def global_exception_handler(exc, context):
    response = exception_handler(exc, context)
    request_id = structlog.contextvars.get_contextvars().get("request_id", "unknown")

    request = context.get("request")
    user = request.user if request and request.user and request.user.is_authenticated else None

    log_data = {
        "exception": exc.__class__.__name__,
        "detail": str(exc),
        "request_path": request.path if request else "unknown",
        "user_id": str(user.id) if user else "anonymous",
    }

    if response is None:
        logger.error("Internal Server Error", **log_data, exc_info=exc)
        return Response(
            {
                "error": {
                    "code": "server_error",
                    "message": "A critical server error occurred. Please contact support.",
                    "request_id": request_id,
                }
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )

    logger.warning("API Exception Handler Triggered", **log_data)

    raw_data = response.data
    if isinstance(raw_data, dict):
        if "detail" in raw_data:
            message = str(raw_data["detail"])
        else:
            message = {
                key: [str(item) for item in val] if isinstance(val, list) else str(val) for key, val in raw_data.items()
            }
    elif isinstance(raw_data, list):
        message = ", ".join([str(item) for item in raw_data])
    else:
        message = str(raw_data)

    custom_response_data = {
        "error": {"code": getattr(exc, "default_code", "api_error"), "message": message, "request_id": request_id}
    }

    response.data = custom_response_data
    return response
