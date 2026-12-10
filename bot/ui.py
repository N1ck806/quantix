"""Reusable screens for the Quantix bot."""
from __future__ import annotations

from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.models.user import User
from app.services.telegram import (
    issue_login_token,
    mask_phone,
    profile_payload,
    site_login_url,
)
from bot.config import Settings
from bot.keyboards import (
    app_keyboard,
    contact_keyboard,
    language_keyboard,
    login_keyboard,
    main_menu,
    unlink_keyboard,
)
from bot.states import LinkStates
from bot.texts import language_name, t


def linked_user(chat_id: int | str) -> User | None:
    return User.get_by_telegram_chat(chat_id)


async def edit_or_send(callback: CallbackQuery, text: str, markup) -> None:
    """Replace the message a button belongs to, falling back to a new one."""
    message = callback.message
    if message is None:
        await callback.bot.send_message(callback.from_user.id, text, reply_markup=markup)
        return
    try:
        await message.edit_text(text, reply_markup=markup)
    except Exception:
        await message.answer(text, reply_markup=markup)


def account_name(user: User | None) -> str:
    return user.full_name() if user else ""


def telegram_value(user: User | None, lang: str) -> str:
    if not user:
        return t(lang, "status_not_linked")
    if user.telegram_username:
        return "@" + user.telegram_username
    return t(lang, "status_linked")


def password_value(user: User | None, lang: str) -> str:
    if user and user.password_set:
        return t(lang, "status_password_set")
    return t(lang, "status_password_not_set")


def phone_value(user: User | None, lang: str) -> str:
    if not user or not user.phone:
        return t(lang, "none")
    suffix = (
        t(lang, "status_phone_verified")
        if user.telegram_phone_verified_at
        else t(lang, "status_phone_not_verified")
    )
    return f"{mask_phone(user.phone)} · {suffix}"


async def send_main_menu(
    message: Message,
    lang: str,
    settings: Settings,
    text: str | None = None,
) -> None:
    user = linked_user(message.chat.id)
    if text is None:
        if user:
            text = t(
                lang,
                "start_linked",
                name=user.first_name,
                account=account_name(user),
            )
        else:
            text = t(
                lang,
                "start_guest",
                name=(message.from_user.first_name if message.from_user else "") or "друг",
            )
    await message.answer(
        text,
        reply_markup=main_menu(lang, bool(user), settings.public_base_url),
    )


async def edit_main_menu(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
    text: str | None = None,
) -> None:
    user = linked_user(callback.from_user.id)
    if text is None:
        if user:
            text = t(
                lang,
                "start_linked",
                name=user.first_name,
                account=account_name(user),
            )
        else:
            text = t(lang, "start_guest", name=callback.from_user.first_name or "друг")
    markup = main_menu(lang, bool(user), settings.public_base_url)
    message = callback.message
    if message is None:
        await callback.bot.send_message(
            callback.from_user.id,
            text,
            reply_markup=markup,
        )
        return
    try:
        await message.edit_text(text, reply_markup=markup)
    except Exception:
        await message.answer(text, reply_markup=markup)


async def send_help(message: Message, lang: str, settings: Settings) -> None:
    user = linked_user(message.chat.id)
    await message.answer(
        t(lang, "help"),
        reply_markup=main_menu(lang, bool(user), settings.public_base_url),
    )


async def send_profile(message: Message, lang: str, settings: Settings) -> None:
    user = linked_user(message.chat.id)
    if not user:
        await message.answer(
            t(lang, "profile_not_linked"),
            reply_markup=main_menu(lang, False, settings.public_base_url),
        )
        return
    profile = profile_payload(user)
    text = t(
        lang,
        "profile_text",
        name=user.full_name(),
        phone=mask_phone(user.phone),
        telegram=telegram_value(user, lang),
        email=user.email or t(lang, "not_set"),
        city=user.city or t(lang, "not_set"),
        days=profile.get("member_days", 0),
        password=password_value(user, lang),
        user_id=user.id,
    )
    await message.answer(
        text,
        reply_markup=main_menu(lang, True, settings.public_base_url),
    )


async def send_status(message: Message, lang: str, settings: Settings) -> None:
    user = linked_user(message.chat.id)
    text = t(
        lang,
        "status_text",
        telegram=t(lang, "status_linked") if user else t(lang, "status_not_linked"),
        account=account_name(user) or t(lang, "none"),
        phone=phone_value(user, lang),
        password=password_value(user, lang),
    )
    await message.answer(
        text,
        reply_markup=main_menu(lang, bool(user), settings.public_base_url),
    )


async def send_language(message: Message, lang: str) -> None:
    await message.answer(
        t(lang, "language_text"),
        reply_markup=language_keyboard(lang),
    )


async def send_app(message: Message, lang: str, settings: Settings) -> None:
    if not settings.mini_app_url.startswith("https://"):
        await message.answer(
            t(lang, "app_unavailable"),
            reply_markup=main_menu(lang, bool(linked_user(message.chat.id)), settings.public_base_url),
        )
        return
    await message.answer(
        t(lang, "app_text"),
        reply_markup=app_keyboard(lang, settings.public_base_url),
    )


async def send_login_link(message: Message, lang: str, settings: Settings) -> None:
    user = linked_user(message.chat.id)
    if not user:
        await message.answer(
            t(lang, "profile_not_linked"),
            reply_markup=main_menu(lang, False, settings.public_base_url),
        )
        return
    if not settings.public_base_url.startswith("https://"):
        await message.answer(
            t(lang, "login_unavailable"),
            reply_markup=main_menu(lang, True, settings.public_base_url),
        )
        return
    raw = issue_login_token(
        user.id,
        user.telegram_chat_id,
        purpose="site",
        ttl_minutes=settings.login_ttl_minutes,
    )
    url = site_login_url(settings.public_base_url, raw)
    await message.answer(
        t(
            lang,
            "login_link_text",
            minutes=settings.login_ttl_minutes,
            account=account_name(user),
        ),
        reply_markup=login_keyboard(lang, url, settings.public_base_url),
    )


async def send_unlink_confirm(message: Message, lang: str, settings: Settings) -> None:
    user = linked_user(message.chat.id)
    if not user:
        await message.answer(
            t(lang, "unlink_not_linked"),
            reply_markup=main_menu(lang, False, settings.public_base_url),
        )
        return
    await message.answer(
        t(lang, "unlink_confirm"),
        reply_markup=unlink_keyboard(lang),
    )


async def begin_link(
    message: Message,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    user = linked_user(message.chat.id)
    if user:
        await message.answer(
            t(lang, "link_already_linked", account=account_name(user)),
            reply_markup=main_menu(lang, True, settings.public_base_url),
        )
        return
    await state.set_state(LinkStates.waiting_phone)
    await message.answer(
        t(lang, "link_intro"),
        reply_markup=contact_keyboard(lang),
    )


async def language_changed(message: Message, lang: str, settings: Settings) -> None:
    await message.answer(
        t(lang, "language_changed", language=language_name(lang)),
        reply_markup=main_menu(lang, bool(linked_user(message.chat.id)), settings.public_base_url),
    )
