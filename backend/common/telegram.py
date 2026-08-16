import requests
import structlog
from django.conf import settings

logger = structlog.get_logger(__name__)


def format_otp_message(otp_code: str) -> str:
    """
    Formats the OTP code into a professional HTML message.
    """
    return (
        f"🔐 <b>Sarhisob Kirish Kodingiz</b>\n"
        f"──────────────────\n"
        f"Sizning vaqtinchalik kirish kodingiz:\n\n"
        f"👉 <code>{otp_code}</code> 👈\n\n"
        f"<i>Nusxa olish uchun kod ustiga bosing.\n"
        f"Ushbu kod 5 daqiqa davomida amal qiladi. Kodni hech kimga bermang!</i>"
    )


def get_otp_reply_markup() -> dict:
    """
    Returns the inline keyboard markup containing 'Login' and 'Yangilash / Renew' buttons.
    """
    login_url = getattr(settings, "FRONTEND_LOGIN_URL", "https://sarhisob.uz/login")
    return {
        "inline_keyboard": [
            [{"text": "Login ↗", "url": login_url}, {"text": "🔄 Yangilash / Renew", "callback_data": "renew_otp"}]
        ]
    }


def send_telegram_otp(telegram_chat_id: str, otp_code: str) -> bool:
    """
    Sends an OTP code via Telegram Bot API with professional HTML formatting and inline buttons.
    If TELEGRAM_BOT_TOKEN is not configured in settings, falls back to logging the OTP
    to structural logs for safe local debugging.
    """
    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)

    # Structural logging parameters
    log_context = {"chat_id": telegram_chat_id, "otp_code": otp_code}

    if not bot_token or not telegram_chat_id:
        logger.info("MOCK Telegram OTP Code Dispatched", **log_context)
        return True

    try:
        proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
        proxies = {}
        if proxy_url:
            proxies = {
                "http": proxy_url,
                "https": proxy_url,
            }

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": telegram_chat_id,
            "text": format_otp_message(otp_code),
            "parse_mode": "HTML",
            "reply_markup": get_otp_reply_markup(),
        }
        response = requests.post(url, json=payload, timeout=10, proxies=proxies)

        if response.status_code == 200:
            logger.info("Telegram OTP successfully sent", **log_context)
            return True

        logger.error(
            "Telegram API returned non-200 response",
            status_code=response.status_code,
            response_text=response.text,
            **log_context,
        )
        return False

    except Exception as e:
        logger.error("Failed to transmit OTP via Telegram client", error=str(e), **log_context)
        return False
