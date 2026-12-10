"""Aiogram 3 runtime for the Quantix Telegram bot."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    BotCommand,
    ErrorEvent,
    MenuButtonCommands,
    MenuButtonWebApp,
    WebAppInfo,
)

from app import init_db
from app.services.telegram import get_bot_user
from bot.config import Settings, load_settings
from bot.handlers import setup_routers
from bot.middlewares import BotUserMiddleware
from bot.texts import DEFAULT_LANGUAGE, t

logger = logging.getLogger(__name__)


COMMANDS: dict[str, list[BotCommand]] = {
    "ru": [
        BotCommand(command="start", description="Главное меню"),
        BotCommand(command="app", description="Мини-приложение"),
        BotCommand(command="login", description="Войти на сайт"),
        BotCommand(command="profile", description="Профиль"),
        BotCommand(command="status", description="Статус привязки"),
        BotCommand(command="link", description="Привязать аккаунт"),
        BotCommand(command="unlink", description="Отвязать Telegram"),
        BotCommand(command="language", description="Язык"),
        BotCommand(command="help", description="Помощь"),
    ],
    "en": [
        BotCommand(command="start", description="Main menu"),
        BotCommand(command="app", description="Mini app"),
        BotCommand(command="login", description="Sign in to the site"),
        BotCommand(command="profile", description="Profile"),
        BotCommand(command="status", description="Link status"),
        BotCommand(command="link", description="Link account"),
        BotCommand(command="unlink", description="Unlink Telegram"),
        BotCommand(command="language", description="Language"),
        BotCommand(command="help", description="Help"),
    ],
    "uz": [
        BotCommand(command="start", description="Asosiy menyu"),
        BotCommand(command="app", description="Mini ilova"),
        BotCommand(command="login", description="Saytga kirish"),
        BotCommand(command="profile", description="Profil"),
        BotCommand(command="status", description="Bog‘lanish holati"),
        BotCommand(command="link", description="Hisobni bog‘lash"),
        BotCommand(command="unlink", description="Telegramni uzish"),
        BotCommand(command="language", description="Til"),
        BotCommand(command="help", description="Yordam"),
    ],
}


async def configure_bot(bot: Bot, settings: Settings) -> None:
    """Register commands and the mini-app menu button."""
    try:
        await bot.set_my_commands(COMMANDS["ru"])
        for language_code, commands in COMMANDS.items():
            await bot.set_my_commands(commands, language_code=language_code)
    except TelegramAPIError as exc:
        logger.warning("Could not set bot commands: %s", exc)

    try:
        if settings.mini_app_url.startswith("https://"):
            await bot.set_chat_menu_button(
                menu_button=MenuButtonWebApp(
                    text=t("ru", "menu_app"),
                    web_app=WebAppInfo(url=settings.mini_app_url),
                )
            )
        else:
            await bot.set_chat_menu_button(menu_button=MenuButtonCommands())
    except TelegramAPIError as exc:
        logger.warning("Could not set chat menu button: %s", exc)


async def run_bot(settings: Settings | None = None) -> None:
    settings = settings or load_settings()
    init_db()

    bot = Bot(
        token=settings.token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dispatcher = Dispatcher(storage=MemoryStorage(), settings=settings)
    dispatcher.message.outer_middleware(BotUserMiddleware())
    dispatcher.callback_query.outer_middleware(BotUserMiddleware())
    dispatcher.include_router(setup_routers())

    @dispatcher.errors()
    async def on_error(event: ErrorEvent, bot: Bot) -> None:
        logger.error("Unhandled update error", exc_info=event.exception)
        update = event.update
        chat_id = None
        if update.message is not None:
            chat_id = update.message.chat.id
        elif update.callback_query is not None:
            chat_id = update.callback_query.from_user.id
            try:
                await update.callback_query.answer()
            except TelegramAPIError:
                pass
        if chat_id is None:
            return
        try:
            bot_user = get_bot_user(chat_id) or {}
            lang = bot_user.get("language") or DEFAULT_LANGUAGE
            await bot.send_message(chat_id, t(lang, "error_generic"))
        except Exception:
            logger.debug("Could not notify the chat about an error", exc_info=True)

    try:
        # The site may have registered a webhook before; polling and webhooks
        # are mutually exclusive in Telegram.
        try:
            await bot.delete_webhook(drop_pending_updates=False)
        except Exception as e:
            print("[bot] Не удалось удалить webhook (нет сети?):", e)
        await configure_bot(bot, settings)
        logger.info("Quantix bot started (public URL: %s)", settings.public_base_url or "local")
        try:
            await dispatcher.start_polling(
                bot,
                allowed_updates=dispatcher.resolve_used_update_types(),
            )
        except Exception as e:
            logger.error("Bot polling failed (no network?): %s", e)
    finally:
        await bot.session.close()
        logger.info("Quantix bot stopped")


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logging.getLogger("aiogram.event").setLevel(logging.WARNING)
    try:
        asyncio.run(run_bot())
    except KeyboardInterrupt:
        logger.info("Bot interrupted")


if __name__ == "__main__":
    main()
