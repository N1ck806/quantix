"""Middleware that keeps a bot-user row and the chosen language in sync."""
from __future__ import annotations

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject

from app.services.telegram import get_bot_user, upsert_bot_user
from bot.texts import DEFAULT_LANGUAGE, normalize_language


class BotUserMiddleware(BaseMiddleware):
    async def __call__(self, handler, event: TelegramObject, data: dict):
        from_user = data.get("event_from_user")
        if from_user is not None:
            existing = get_bot_user(from_user.id)
            language = existing.get("language") if existing else normalize_language(from_user.language_code)
            bot_user = upsert_bot_user(
                chat_id=from_user.id,
                telegram_user_id=from_user.id,
                username=from_user.username,
                first_name=from_user.first_name,
                last_name=from_user.last_name,
                language=language,
            )
            data["bot_user"] = bot_user
            data["lang"] = bot_user.get("language") or language or DEFAULT_LANGUAGE
        else:
            data["bot_user"] = {}
            data["lang"] = DEFAULT_LANGUAGE
        return await handler(event, data)
