"""Router registry for the Quantix bot."""
from __future__ import annotations

from aiogram import Router

from bot.handlers import account, common, fallback, linking


def setup_routers() -> Router:
    root = Router(name="quantix")
    # Commands first, then the phone flow, inline menus and finally fallbacks.
    root.include_routers(
        common.router,
        linking.router,
        account.router,
        fallback.router,
    )
    return root
