from html import escape
from ipaddress import ip_address
from urllib.parse import parse_qsl, urlencode, urlsplit

import requests
import structlog
from django.conf import settings
from django.core import signing

logger = structlog.get_logger(__name__)
LOGIN_LINK_SALT = "telegram-otp-login"


class TelegramDeliveryError(Exception):
    def __init__(self, code: str, *, retry_after: int | None = None, uncertain: bool = False):
        super().__init__(code)
        self.retry_after = retry_after
        self.uncertain = uncertain


def _post_telegram_message(bot_token, payload):
    proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
    proxies = {"http": proxy_url, "https": proxy_url} if proxy_url else {}
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    return requests.post(url, json=payload, timeout=(5, 10), proxies=proxies, allow_redirects=False)


def send_telegram_reminder(chat_id: str, title: str, message: str) -> int:
    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
    if not bot_token:
        raise TelegramDeliveryError("telegram_bot_not_configured")
    if not chat_id or not chat_id.isascii() or not chat_id.isdecimal() or int(chat_id) <= 0:
        raise TelegramDeliveryError("telegram_private_chat_not_linked")

    text = f"🔔 Eslatma: {title}"
    if message and message != f"Eslatma: {title}":
        text = f"{text}\n\n{message}"
    # Keep the payload within the limit even when every character uses two UTF-16 units.
    text = text.encode("utf-16-le")[:8192].decode("utf-16-le", errors="ignore")

    try:
        response = _post_telegram_message(bot_token, {"chat_id": chat_id, "text": text})
    except requests.ConnectTimeout:
        raise TelegramDeliveryError("telegram_connect_timeout", retry_after=30) from None
    except requests.RequestException:
        raise TelegramDeliveryError("telegram_response_unconfirmed", uncertain=True) from None

    try:
        data = response.json()
    except ValueError:
        data = None
    if response.status_code == 429:
        parameters = data.get("parameters") if isinstance(data, dict) else None
        retry_after = parameters.get("retry_after") if isinstance(parameters, dict) else None
        delay = max(1, retry_after) if isinstance(retry_after, int) and not isinstance(retry_after, bool) else 60
        raise TelegramDeliveryError("telegram_rate_limited", retry_after=delay)
    if response.status_code == 200 and isinstance(data, dict) and data.get("ok") is True:
        result = data.get("result")
        message_id = result.get("message_id") if isinstance(result, dict) else None
        if isinstance(message_id, int) and not isinstance(message_id, bool) and message_id > 0:
            return message_id
    if 400 <= response.status_code < 500:
        raise TelegramDeliveryError(f"telegram_rejected_{response.status_code}")
    raise TelegramDeliveryError("telegram_response_unconfirmed", uncertain=True)


def format_otp_message(otp_code: str, telegram_handle: str | None = None) -> str:
    """
    Formats the OTP code into a professional HTML message.
    """
    handle_line = (
        f"Telegram foydalanuvchi nomi: <code>@{escape(telegram_handle.lstrip('@'))}</code>\n" if telegram_handle else ""
    )
    return (
        f"🔐 <b>Sarhisob Kirish Kodingiz</b>\n"
        f"──────────────────\n"
        f"Sizning vaqtinchalik kirish kodingiz:\n\n"
        f"👉 <code>{otp_code}</code> 👈\n\n"
        f"{handle_line}"
        f"<i>Nusxa olish uchun kod ustiga bosing.\n"
        f"Ushbu kod 5 daqiqa davomida amal qiladi. Kodni hech kimga bermang!</i>"
    )


def get_otp_login_url(telegram_handle=None, login_token=None) -> str:
    login_url = settings.FRONTEND_LOGIN_URL
    if not telegram_handle:
        return login_url
    parsed = urlsplit(login_url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    query["login"] = signing.dumps(telegram_handle, salt=LOGIN_LINK_SALT)
    if login_token:
        query["token"] = login_token
    return parsed._replace(query=urlencode(query)).geturl()


def get_bot_login_response(otp_code, telegram_handle, login_token=None):
    login_url = get_otp_login_url(telegram_handle, login_token)
    markup = get_otp_reply_markup(login_url=login_url)
    text = format_otp_message(otp_code, telegram_handle)
    if urlsplit(login_url).hostname in {"localhost", "127.0.0.1", "::1"}:
        text += f"\n\nLokal Login manzilini shu kompyuter brauzeriga nusxalang:\n<code>{escape(login_url)}</code>"
    return text, markup


def get_otp_reply_markup(*, include_renew=True, telegram_handle=None, login_url=None) -> dict:
    """
    Returns the inline keyboard markup containing 'Login' and 'Yangilash / Renew' buttons.
    """
    login_url = login_url or get_otp_login_url(telegram_handle)
    parsed = urlsplit(login_url)
    host = parsed.hostname or ""
    buttons = [{"text": "🔄 Yangilash / Renew", "callback_data": "renew_otp"}] if include_renew else []
    try:
        public_host = ip_address(host).is_global
    except ValueError:
        public_host = "." in host and not host.endswith((".local", ".localhost"))
    if parsed.scheme == "https" and public_host:
        buttons.insert(0, {"text": "🔐 Saytga kirish", "url": login_url})
    return {"inline_keyboard": [buttons] if buttons else []}


def send_telegram_otp(telegram_chat_id: str, otp_code: str, telegram_handle: str | None = None) -> bool:
    """
    Sends an OTP code via Telegram Bot API with professional HTML formatting and inline buttons.
    """
    bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)

    if not bot_token or not telegram_chat_id:
        logger.warning("Telegram OTP delivery is unavailable")
        return False

    try:
        payload = {
            "chat_id": telegram_chat_id,
            "text": format_otp_message(otp_code),
            "parse_mode": "HTML",
        }
        markup = get_otp_reply_markup(include_renew=False, telegram_handle=telegram_handle)
        if markup["inline_keyboard"]:
            payload["reply_markup"] = markup
        response = _post_telegram_message(bot_token, payload)

        if response.status_code == 200 and response.json().get("ok") is True:
            logger.info("Telegram OTP successfully sent")
            return True

        logger.error(
            "Telegram API returned non-200 response",
            status_code=response.status_code,
        )
        return False

    except requests.RequestException as exc:
        logger.error("Failed to transmit OTP via Telegram client", error_type=type(exc).__name__)
        return False
