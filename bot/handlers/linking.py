"""Phone confirmation flow and one-tap account linking."""
from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.models.user import User, normalize_phone
from app.services.telegram import (
    close_link_request,
    close_pending_link_requests,
    confirm_link_request,
    create_link_request,
    get_link_request,
    mask_phone,
    set_bot_user_state,
)
from bot.config import Settings
from bot.keyboards import (
    confirm_link_keyboard,
    contact_keyboard,
    main_menu,
    remove_keyboard,
)
from bot.texts import t
from bot.ui import edit_or_send, linked_user

router = Router(name="linking")


def _error_text(lang: str, error: str | None) -> str:
    key = {
        "chat_in_use": "link_chat_in_use",
        "account_linked_elsewhere": "link_account_linked_elsewhere",
        "phone_exists": "link_phone_exists",
        "expired": "link_expired",
        "not_found": "link_not_found",
        "user_not_found": "link_not_found",
        "already_processed": "link_processed",
        "invalid_phone": "link_phone_invalid",
        "invalid_code": "link_code_invalid",
    }.get(error or "", "error_generic")
    return t(lang, key)


@router.message(F.contact)
async def handle_contact(
    message: Message,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    contact = message.contact
    if contact is None or message.from_user is None:
        return

    # Telegram only lets a user share their own number through request_contact.
    # Checking user_id prevents somebody from forwarding a foreign contact.
    if contact.user_id != message.from_user.id:
        await message.answer(
            t(lang, "link_phone_wrong_user"),
            reply_markup=contact_keyboard(lang),
        )
        return

    phone = normalize_phone(contact.phone_number)
    if not phone:
        await message.answer(
            t(lang, "link_phone_invalid"),
            reply_markup=contact_keyboard(lang),
        )
        return

    user = linked_user(message.chat.id)
    if user:
        await state.clear()
        set_bot_user_state(message.chat.id, "idle")
        await message.answer(
            t(lang, "link_already_linked", account=user.full_name()),
            reply_markup=main_menu(lang, True, settings.public_base_url),
        )
        return

    existing = User.get_by_phone(phone)
    close_pending_link_requests(message.chat.id, "cancelled")

    if existing:
        if existing.telegram_chat_id and str(existing.telegram_chat_id) != str(message.chat.id):
            await message.answer(
                t(lang, "link_account_linked_elsewhere"),
                reply_markup=contact_keyboard(lang),
            )
            return
        nonce = create_link_request(
            message.chat.id,
            message.from_user.id,
            phone,
            mode="link",
            user_id=existing.id,
            ttl_minutes=settings.link_ttl_minutes,
        )
        text = t(
            lang,
            "link_confirm_existing",
            phone=mask_phone(phone),
            account=existing.full_name(),
        )
    else:
        nonce = create_link_request(
            message.chat.id,
            message.from_user.id,
            phone,
            mode="create",
            ttl_minutes=settings.link_ttl_minutes,
        )
        text = t(lang, "link_confirm_create", phone=mask_phone(phone))

    if not nonce:
        await message.answer(
            t(lang, "error_generic"),
            reply_markup=contact_keyboard(lang),
        )
        return

    await state.clear()
    set_bot_user_state(message.chat.id, "confirm")
    await message.answer(t(lang, "phone_received"), reply_markup=remove_keyboard())
    await message.answer(text, reply_markup=confirm_link_keyboard(lang, nonce))


@router.callback_query(F.data.startswith("link:confirm:"))
async def confirm_link(
    callback: CallbackQuery,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    nonce = callback.data.split(":", 2)[2] if callback.data else ""
    request = get_link_request(nonce)
    mode = (request or {}).get("mode")

    user, error = confirm_link_request(nonce, callback.from_user.id)
    await callback.answer()

    if user:
        await state.clear()
        set_bot_user_state(callback.from_user.id, "idle")
        if mode == "create":
            text = t(lang, "link_success_new", name=user.first_name)
        else:
            text = t(lang, "link_success_existing", account=user.full_name())
        await edit_or_send(
            callback,
            text,
            main_menu(lang, True, settings.public_base_url),
        )
        return

    await edit_or_send(
        callback,
        _error_text(lang, error),
        main_menu(
            lang,
            bool(linked_user(callback.from_user.id)),
            settings.public_base_url,
        ),
    )


@router.callback_query(F.data.startswith("link:cancel:"))
async def cancel_link(
    callback: CallbackQuery,
    state: FSMContext,
    lang: str,
    settings: Settings,
) -> None:
    nonce = callback.data.split(":", 2)[2] if callback.data else ""
    close_link_request(nonce, "cancelled")
    await state.clear()
    set_bot_user_state(callback.from_user.id, "idle")
    await callback.answer()
    await edit_or_send(
        callback,
        t(lang, "link_cancelled"),
        main_menu(
            lang,
            bool(linked_user(callback.from_user.id)),
            settings.public_base_url,
        ),
    )
