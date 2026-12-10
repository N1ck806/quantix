"""Last-resort handlers for plain text, codes and unknown callbacks."""
from __future__ import annotations

from aiogram import Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.config import Settings
from bot.handlers.common import CODE_RE, try_link_code
from bot.keyboards import contact_keyboard, main_menu
from bot.states import LinkStates
from bot.texts import t
from bot.ui import linked_user

router = Router(name="fallback")


@router.message()
async def fallback_message(
    message: Message,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    text = (message.text or "").strip()
    code = text.upper()
    if CODE_RE.fullmatch(code):
        await try_link_code(message, code, lang, settings, state)
        return

    current = await state.get_state()
    if current == LinkStates.waiting_phone.state:
        await message.answer(
            t(lang, "link_remind_phone"),
            reply_markup=contact_keyboard(lang),
        )
        return

    await message.answer(
        t(lang, "unknown"),
        reply_markup=main_menu(
            lang,
            bool(linked_user(message.chat.id)),
            settings.public_base_url,
        ),
    )


@router.callback_query()
async def fallback_callback(callback: CallbackQuery, lang: str) -> None:
    await callback.answer(t(lang, "unknown"))
