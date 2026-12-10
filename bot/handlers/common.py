"""Shared bot commands: /start, /help, /app, /login and friends."""
from __future__ import annotations

import re

from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.services.telegram import (
    close_pending_link_requests,
    link_with_code,
    set_bot_user_state,
)
from bot.config import Settings
from bot.keyboards import main_menu, remove_keyboard
from bot.states import LinkStates
from bot.texts import t
from bot.ui import (
    begin_link,
    linked_user,
    send_app,
    send_help,
    send_language,
    send_login_link,
    send_main_menu,
    send_profile,
    send_status,
    send_unlink_confirm,
)

router = Router(name="common")

# The site generates codes from this alphabet: no I/O/0/1 to avoid mistakes.
CODE_RE = re.compile(r"^[A-HJ-NP-Z2-9]{8}$")


def start_payload(message: Message) -> str:
    parts = (message.text or "").split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


async def try_link_code(
    message: Message,
    code: str,
    lang: str,
    settings: Settings,
    state: FSMContext | None = None,
) -> bool:
    """Link the chat using an 8-character code from the website settings."""
    code = (code or "").strip().upper()
    if not CODE_RE.fullmatch(code):
        return False

    current = await state.get_state() if state is not None else None
    user, error = link_with_code(
        message.chat.id,
        message.from_user.username if message.from_user else None,
        code,
        settings.secret_key,
    )
    if user:
        if state is not None:
            await state.clear()
        set_bot_user_state(message.chat.id, "idle")
        text = t(lang, "link_code_success", account=user.full_name())
        if current == LinkStates.waiting_phone.state:
            await message.answer(text, reply_markup=remove_keyboard())
            await send_main_menu(message, lang, settings, text=t(lang, "main_menu"))
        else:
            await message.answer(
                text,
                reply_markup=main_menu(lang, True, settings.public_base_url),
            )
        return True

    if error == "chat_in_use":
        text = t(lang, "link_chat_in_use")
    elif error == "account_linked_elsewhere":
        text = t(lang, "link_account_linked_elsewhere")
    else:
        text = t(lang, "link_code_invalid")
    await message.answer(
        text,
        reply_markup=main_menu(lang, bool(linked_user(message.chat.id)), settings.public_base_url),
    )
    return False


async def _reset_state(message: Message, state: FSMContext) -> bool:
    current = await state.get_state()
    await state.clear()
    set_bot_user_state(message.chat.id, "idle")
    close_pending_link_requests(message.chat.id, "cancelled")
    return current == LinkStates.waiting_phone.state


@router.message(CommandStart())
async def start(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    had_phone_keyboard = await _reset_state(message, state)
    if had_phone_keyboard:
        await message.answer(t(lang, "main_menu"), reply_markup=remove_keyboard())

    payload = start_payload(message)
    if payload.lower() == "link":
        await begin_link(message, state, lang, settings)
        return
    if payload.lower() in ("login", "site_login", "site-login"):
        await send_login_link(message, lang, settings)
        return
    if CODE_RE.fullmatch(payload.upper()):
        await try_link_code(message, payload, lang, settings, state)
        return
    await send_main_menu(message, lang, settings)


@router.message(Command("help"))
async def help_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_help(message, lang, settings)


@router.message(Command("app"))
async def app_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_app(message, lang, settings)


@router.message(Command("login"))
async def login_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_login_link(message, lang, settings)


@router.message(Command("profile"))
async def profile_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_profile(message, lang, settings)


@router.message(Command("status"))
async def status_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_status(message, lang, settings)


@router.message(Command("language"))
async def language_command(message: Message, state: FSMContext, lang: str) -> None:
    await _reset_state(message, state)
    await send_language(message, lang)


@router.message(Command("unlink"))
async def unlink_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await send_unlink_confirm(message, lang, settings)


@router.message(Command("link"))
async def link_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    await _reset_state(message, state)
    await begin_link(message, state, lang, settings)


@router.message(Command("cancel"))
async def cancel_command(message: Message, state: FSMContext, lang: str, settings: Settings) -> None:
    current = await state.get_state()
    await _reset_state(message, state)
    if current == LinkStates.waiting_phone.state:
        await message.answer(t(lang, "link_cancelled"), reply_markup=remove_keyboard())
    await send_main_menu(message, lang, settings)
