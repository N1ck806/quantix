"""Inline and reply keyboards for the Quantix bot."""
from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
    WebAppInfo,
)

from bot.texts import language_name, t


def _webapp(url: str, text: str) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, web_app=WebAppInfo(url=url))


def main_menu(lang: str, linked: bool, public_base_url: str) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    mini_url = ""
    if public_base_url.startswith("https://"):
        mini_url = public_base_url.rstrip("/") + "/telegram/app"

    if linked:
        if mini_url:
            rows.append([_webapp(mini_url, t(lang, "menu_app"))])
        rows.append(
            [
                InlineKeyboardButton(text=t(lang, "menu_profile"), callback_data="menu:profile"),
                InlineKeyboardButton(text=t(lang, "menu_login"), callback_data="menu:login"),
            ]
        )
        rows.append(
            [
                InlineKeyboardButton(text=t(lang, "menu_status"), callback_data="menu:status"),
                InlineKeyboardButton(text=t(lang, "menu_language"), callback_data="menu:language"),
            ]
        )
        rows.append(
            [
                InlineKeyboardButton(text=t(lang, "menu_help"), callback_data="menu:help"),
                InlineKeyboardButton(text=t(lang, "menu_unlink"), callback_data="menu:unlink"),
            ]
        )
    else:
        rows.append(
            [InlineKeyboardButton(text=t(lang, "menu_link"), callback_data="menu:link")]
        )
        if mini_url:
            rows.append([_webapp(mini_url, t(lang, "menu_app"))])
        rows.append(
            [
                InlineKeyboardButton(text=t(lang, "menu_language"), callback_data="menu:language"),
                InlineKeyboardButton(text=t(lang, "menu_help"), callback_data="menu:help"),
            ]
        )

    if public_base_url.startswith("http"):
        rows.append(
            [
                InlineKeyboardButton(
                    text=t(lang, "menu_site"),
                    url=public_base_url.rstrip("/") + "/",
                )
            ]
        )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def contact_keyboard(lang: str) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=t(lang, "share_phone"), request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
        input_field_placeholder=t(lang, "share_phone"),
    )


def remove_keyboard() -> ReplyKeyboardRemove:
    return ReplyKeyboardRemove()


def confirm_link_keyboard(lang: str, nonce: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "confirm_button"),
                    callback_data="link:confirm:" + nonce,
                ),
                InlineKeyboardButton(
                    text=t(lang, "cancel_button"),
                    callback_data="link:cancel:" + nonce,
                ),
            ]
        ]
    )


def language_keyboard(lang: str) -> InlineKeyboardMarkup:
    rows = []
    for code in ("ru", "uz", "en"):
        mark = "✅ " if code == lang else ""
        rows.append(
            [
                InlineKeyboardButton(
                    text=mark + language_name(code),
                    callback_data="lang:" + code,
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton(text=t(lang, "menu_home"), callback_data="menu:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def unlink_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=t(lang, "unlink_confirm_button"),
                    callback_data="unlink:confirm",
                ),
                InlineKeyboardButton(
                    text=t(lang, "cancel_button"),
                    callback_data="unlink:cancel",
                ),
            ]
        ]
    )


def login_keyboard(lang: str, login_url: str, public_base_url: str) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text=t(lang, "login_button"), url=login_url)]]
    if public_base_url.startswith("https://"):
        rows.append(
            [
                _webapp(
                    public_base_url.rstrip("/") + "/telegram/app",
                    t(lang, "menu_app"),
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton(text=t(lang, "menu_home"), callback_data="menu:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def app_keyboard(lang: str, public_base_url: str) -> InlineKeyboardMarkup:
    rows = []
    if public_base_url.startswith("https://"):
        rows.append(
            [
                _webapp(
                    public_base_url.rstrip("/") + "/telegram/app",
                    t(lang, "app_button"),
                )
            ]
        )
    rows.append(
        [InlineKeyboardButton(text=t(lang, "menu_home"), callback_data="menu:home")]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def back_keyboard(lang: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=t(lang, "menu_home"), callback_data="menu:home")]
        ]
    )
