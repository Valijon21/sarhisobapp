import asyncio
import random

import structlog
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import TelegramChat, UserProfile
from common.telegram import format_otp_message

logger = structlog.get_logger("telegram_bot")
User = get_user_model()
router = Router()


@sync_to_async
def get_or_register_user(from_user, chat_id):
    """
    Looks up or registers a User and updates their TelegramChat mapping.
    Runs synchronously via sync_to_async.
    """
    username = from_user.username
    if not username:
        username = f"tg_{chat_id}"
    username_clean = username.lower().strip().lstrip("@")

    logger.info("Resolving user mapping from Telegram", telegram_chat_id=chat_id, username=username_clean)

    # 1. Update/create TelegramChat mapping link
    TelegramChat.objects.update_or_create(username=username_clean, defaults={"chat_id": str(chat_id)})

    # 2. Check if user already exists
    user = User.objects.filter(username=username_clean).first()
    if not user:
        profile = UserProfile.objects.filter(telegram_handle__iexact=username_clean).first()
        if profile:
            user = profile.user

    # 3. Auto-Register if user is brand new
    if not user:
        first_name = from_user.first_name or "Foydalanuvchi"
        last_name = from_user.last_name or "Telegram"
        user = User.objects.create(
            username=username_clean,
            email=f"{username_clean}@sarhisob.local",
            first_name=first_name,
            last_name=last_name,
            is_active=True,
        )
        user.set_unusable_password()
        user.save()

        profile, _ = UserProfile.objects.get_or_create(
            user=user, defaults={"telegram_handle": username_clean, "telegram_chat_id": str(chat_id)}
        )
        logger.info("Registered new user from Telegram integration", username=username_clean, user_id=user.id)
    else:
        # Existing user: get or create UserProfile
        profile, _ = UserProfile.objects.get_or_create(
            user=user, defaults={"telegram_handle": username_clean, "telegram_chat_id": str(chat_id)}
        )
        # Sync chat_id if empty or changed
        if profile.telegram_chat_id != str(chat_id):
            profile.telegram_chat_id = str(chat_id)
            profile.save()
            logger.info("Synchronized Telegram chat ID for existing user", username=username_clean, new_chat_id=chat_id)
        else:
            logger.debug("Existing user verified", username=username_clean, user_id=user.id)

    return profile


@sync_to_async
def generate_and_save_otp(profile):
    """
    Generates a unique 6-digit OTP code and saves it to the user profile.
    """
    while True:
        otp_code = f"{random.randint(100000, 999999)}"
        if not UserProfile.objects.filter(otp_code=otp_code, otp_expiry__gt=timezone.now()).exists():
            break
    otp_expiry = timezone.now() + timezone.timedelta(minutes=5)
    profile.otp_code = otp_code
    profile.otp_expiry = otp_expiry
    profile.save()
    logger.info("Generated and saved new login OTP", username=profile.telegram_handle, otp_expiry=str(otp_expiry))
    return otp_code


@sync_to_async
def renew_otp_by_chat_id(chat_id):
    """
    Renews the OTP code for a user matching the given Telegram chat ID.
    """
    logger.info("Attempting OTP renewal lookup", telegram_chat_id=chat_id)
    profile = UserProfile.objects.filter(telegram_chat_id=str(chat_id)).first()
    if not profile:
        logger.warning("Failed to renew OTP: No user profile linked to Telegram chat ID", telegram_chat_id=chat_id)
        return None
    while True:
        otp_code = f"{random.randint(100000, 999999)}"
        if not UserProfile.objects.filter(otp_code=otp_code, otp_expiry__gt=timezone.now()).exists():
            break
    otp_expiry = timezone.now() + timezone.timedelta(minutes=5)
    profile.otp_code = otp_code
    profile.otp_expiry = otp_expiry
    profile.save()
    logger.info("Renewed and saved login OTP", username=profile.telegram_handle, otp_expiry=str(otp_expiry))
    return otp_code


@router.message()
async def handle_message(message: Message):
    """
    Handles all incoming text messages. Dispatches OTP code and shows inline actions.
    """
    from_user = message.from_user
    chat_id = message.chat.id

    logger.info(
        "Incoming text message received in Telegram Bot",
        sender_id=from_user.id,
        username=from_user.username,
        text=message.text,
    )

    try:
        # Process ORM tasks in threads
        profile = await get_or_register_user(from_user, chat_id)
        otp_code = await generate_and_save_otp(profile)

        login_url = getattr(settings, "FRONTEND_LOGIN_URL", "https://sarhisob.uz/login")
        markup = InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(text="Login ↗", url=login_url),
                    InlineKeyboardButton(text="🔄 Yangilash / Renew", callback_data="renew_otp"),
                ]
            ]
        )

        text = format_otp_message(otp_code)
        await message.answer(text=text, reply_markup=markup)
        logger.info(
            "Successfully dispatched OTP response is sent to user",
            telegram_chat_id=chat_id,
            username=from_user.username,
        )
    except Exception:
        logger.exception("Failed to process message in Telegram Bot", sender_id=chat_id)


@router.callback_query(F.data == "renew_otp")
async def handle_renew_otp(callback: CallbackQuery):
    """
    Handles the "Yangilash / Renew" button tap. Regenerates details & edits active message.
    """
    chat_id = callback.message.chat.id
    logger.info(
        "Received OTP renewal callback query request",
        sender_id=callback.from_user.id,
        chat_id=chat_id,
        message_id=callback.message.message_id,
    )

    try:
        otp_code = await renew_otp_by_chat_id(chat_id)

        if otp_code:
            login_url = getattr(settings, "FRONTEND_LOGIN_URL", "https://sarhisob.uz/login")
            markup = InlineKeyboardMarkup(
                inline_keyboard=[
                    [
                        InlineKeyboardButton(text="Login ↗", url=login_url),
                        InlineKeyboardButton(text="🔄 Yangilash / Renew", callback_data="renew_otp"),
                    ]
                ]
            )
            text = format_otp_message(otp_code)

            await callback.message.edit_text(text=text, reply_markup=markup)
            await callback.answer(text="Kod muvaffaqiyatli yangilandi! / Code successfully renewed!")
            logger.info("Completed OTP renewal updates on existing message", telegram_chat_id=chat_id)
        else:
            await callback.answer(text="Foydalanuvchi topilmadi! / User not found!")
            logger.warning("Declined OTP renewal, user mapping non-existent", telegram_chat_id=chat_id)
    except Exception:
        logger.exception("Failed to process callback query in Telegram Bot", sender_id=chat_id)


class Command(BaseCommand):
    help = "Runs an asynchronous Telegram Bot polling agent using aiogram and django sync_to_async ORM queries"

    def handle(self, *args, **options):
        bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        if not bot_token:
            logger.error("TELEGRAM_BOT_TOKEN is not configured in Django environment.")
            return

        proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
        session = None
        if proxy_url:
            session = AiohttpSession(proxy=proxy_url)
            logger.info("Initializing Telegram bot session with proxy", proxy_url=proxy_url)

        logger.info("Starting up aiogram Bot dispatcher core engine...")
        bot = Bot(token=bot_token, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

        dp = Dispatcher()
        dp.include_router(router)

        logger.info("Subscribing to active updates. Telegram polling agent loop started.")
        try:
            asyncio.run(dp.start_polling(bot))
        except (KeyboardInterrupt, SystemExit):
            logger.info("Telegram updates polling loop intercepted and terminated manually.")
        except Exception:
            logger.exception("Fatal exception in Telegram bot dispatcher thread loop")
