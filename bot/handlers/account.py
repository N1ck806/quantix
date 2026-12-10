"""Inline menu, language switch and unlinking."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app.services.telegram import (
    close_pending_link_requests,
    revoke_user_miniapp_sessions,
    set_bot_user_account,
    set_bot_user_language,
)
from bot.config import Settings
from bot.keyboards import main_menu
from bot.texts import language_name, t
from bot.ui import (
    begin_link,
    edit_main_menu,
    edit_or_send,
    linked_user,
    send_help,
    send_language,
    send_login_link,
    send_profile,
    send_status,
    send_unlink_confirm,
)

router = Router(name="account")


async def _send_from_callback(callback: CallbackQuery, lang: str, sender) -> None:
    """Run a Message-based screen for a callback's chat."""
    if callback.message is not None:
        await sender(callback.message)
        return
    # Inaccessible messages are rare, but the bot should not stay silent.
    await callback.bot.send_message(
        callback.from_user.id,
        t(lang, "error_generic"),
    )


@router.callback_query(F.data == "menu:home")
async def menu_home(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await edit_main_menu(callback, lang, settings)


@router.callback_query(F.data == "menu:profile")
async def menu_profile(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_profile(message, lang, settings),
    )


@router.callback_query(F.data == "menu:status")
async def menu_status(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_status(message, lang, settings),
    )


@router.callback_query(F.data == "menu:help")
async def menu_help(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_help(message, lang, settings),
    )


@router.callback_query(F.data == "menu:language")
async def menu_language(
    callback: CallbackQuery,
    lang: str,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_language(message, lang),
    )


@router.callback_query(F.data == "menu:login")
async def menu_login(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_login_link(message, lang, settings),
    )


@router.callback_query(F.data == "menu:unlink")
async def menu_unlink(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: send_unlink_confirm(message, lang, settings),
    )


@router.callback_query(F.data == "menu:link")
async def menu_link(
    callback: CallbackQuery,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await _send_from_callback(
        callback,
        lang,
        lambda message: begin_link(message, state, lang, settings),
    )


@router.callback_query(F.data.startswith("lang:"))
async def switch_language(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    code = (callback.data or "").split(":", 1)[1]
    new_lang = set_bot_user_language(callback.from_user.id, code)
    text = t(
        new_lang,
        "language_changed",
        language=language_name(new_lang),
    )
    await callback.answer(text)
    await edit_or_send(
        callback,
        text,
        main_menu(
            new_lang,
            bool(linked_user(callback.from_user.id)),
            settings.public_base_url,
        ),
    )


@router.callback_query(F.data == "unlink:confirm")
async def unlink_confirm(
    callback: CallbackQuery,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    user = linked_user(callback.from_user.id)
    await callback.answer()
    if not user:
        await edit_or_send(
            callback,
            t(lang, "unlink_not_linked"),
            main_menu(lang, False, settings.public_base_url),
        )
        return

    user.unlink_telegram()
    revoke_user_miniapp_sessions(user.id)
    close_pending_link_requests(callback.from_user.id, "cancelled")
    set_bot_user_account(callback.from_user.id, None)
    await state.clear()
    await edit_or_send(
        callback,
        t(lang, "unlink_done"),
        main_menu(lang, False, settings.public_base_url),
    )


@router.callback_query(F.data == "unlink:cancel")
async def unlink_cancel(
    callback: CallbackQuery,
    lang: str,
    settings: Settings,
) -> None:
    await callback.answer()
    await edit_or_send(
        callback,
        t(lang, "unlink_cancelled"),
        main_menu(
            lang,
            bool(linked_user(callback.from_user.id)),
            settings.public_base_url,
        ),
    )
