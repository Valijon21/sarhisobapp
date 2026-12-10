import asyncio
import secrets

import structlog
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ChatType, ParseMode
from aiogram.types import CallbackQuery, InlineKeyboardMarkup, Message
from asgiref.sync import sync_to_async
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import TelegramChat, UserProfile
from common.telegram import get_bot_login_response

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

    linked_profile = UserProfile.objects.filter(telegram_chat_id=str(chat_id)).first()
    if linked_profile:
        return linked_profile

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
        if profile.telegram_chat_id and profile.telegram_chat_id != str(chat_id):
            return None
        if not profile.telegram_chat_id:
            profile.telegram_chat_id = str(chat_id)
            profile.save(update_fields=["telegram_chat_id"])
            logger.info("Synchronized Telegram chat ID for existing user", username=username_clean, new_chat_id=chat_id)
        else:
            logger.debug("Existing user verified", username=username_clean, user_id=user.id)

    return profile


def save_otp(profile):
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    otp_expiry = timezone.now() + timezone.timedelta(minutes=5)
    profile.otp_code = otp_code
    profile.otp_expiry = otp_expiry
    profile.otp_attempts = 0
    profile.save(update_fields=["otp_code", "otp_expiry", "otp_attempts"])
    logger.info("Generated and saved new login OTP", username=profile.telegram_handle, otp_expiry=str(otp_expiry))
    return otp_code, profile.issue_login_token()


generate_and_save_otp = sync_to_async(save_otp)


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
    return *save_otp(profile), profile.telegram_handle


@router.message(F.chat.type == ChatType.PRIVATE)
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
    )

    try:
        # Process ORM tasks in threads
        profile = await get_or_register_user(from_user, chat_id)
        if profile is None:
            await message.answer("Bu foydalanuvchi nomi boshqa Sarhisob akkauntiga bog'langan.")
            return
        otp_code, login_token = await generate_and_save_otp(profile)

        text, reply_markup = get_bot_login_response(otp_code, profile.telegram_handle, login_token)
        markup = InlineKeyboardMarkup.model_validate(reply_markup)
        await message.answer(text=text, reply_markup=markup)
        logger.info(
            "Successfully dispatched OTP response is sent to user",
            telegram_chat_id=chat_id,
            username=from_user.username,
        )
    except Exception:
        logger.exception("Failed to process message in Telegram Bot", sender_id=chat_id)
        try:
            await message.answer("Kod yuborishda xatolik yuz berdi. Birozdan keyin qayta urinib ko'ring.")
        except Exception:
            logger.exception("Failed to send error reply in Telegram Bot", sender_id=chat_id)


@router.callback_query(F.data == "renew_otp", F.message.chat.type == ChatType.PRIVATE)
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
        result = await renew_otp_by_chat_id(chat_id)

        if result:
            otp_code, login_token, telegram_handle = result
            text, reply_markup = get_bot_login_response(otp_code, telegram_handle, login_token)
            markup = InlineKeyboardMarkup.model_validate(reply_markup)

            # Answer before the slower edit: Telegram rejects callback answers after a short timeout.
            await callback.answer(text="Kod muvaffaqiyatli yangilandi! / Code successfully renewed!")
            await callback.message.edit_text(text=text, reply_markup=markup)
            logger.info("Completed OTP renewal updates on existing message", telegram_chat_id=chat_id)
        else:
            await callback.answer(text="Foydalanuvchi topilmadi! / User not found!")
            logger.warning("Declined OTP renewal, user mapping non-existent", telegram_chat_id=chat_id)
    except Exception:
        logger.exception("Failed to process callback query in Telegram Bot", sender_id=chat_id)


class Command(BaseCommand):
    help = "Runs an asynchronous Telegram Bot polling agent using aiogram and django sync_to_async ORM queries"

    def handle(self, *_args, **_options):
        bot_token = getattr(settings, "TELEGRAM_BOT_TOKEN", None)
        if not bot_token:
            raise CommandError("TELEGRAM_BOT_TOKEN is not configured.")

        proxy_url = getattr(settings, "TELEGRAM_PROXY", None)
        session = None
        if proxy_url:
            session = AiohttpSession(proxy=proxy_url)
            logger.info("Initializing Telegram bot session with proxy")

        logger.info("Starting up aiogram Bot dispatcher core engine...")
        bot = Bot(token=bot_token, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))

        dp = Dispatcher()
        dp.include_router(router)

        async def start():
            async with bot:
                info = await bot.get_webhook_info()
                if info.url:
                    raise CommandError("This bot has a webhook. Use a separate bot for local polling.")
                identity = await bot.get_me()
                logger.info("telegram_polling_started", bot_username=identity.username)
                await dp.start_polling(bot, close_bot_session=False)

        try:
            asyncio.run(start())
        except (KeyboardInterrupt, SystemExit):
            logger.info("Telegram updates polling loop intercepted and terminated manually.")
        except CommandError:
            raise
        except Exception as exc:
            logger.error("telegram_polling_failed", error_type=type(exc).__name__)
            raise CommandError(f"Telegram polling failed ({type(exc).__name__}).") from None
