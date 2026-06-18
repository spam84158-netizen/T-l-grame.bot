"""
Point d'entrée principal du bot Telegram Premium.
"""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import BOT_TOKEN
from database import init_db
from middlewares import BanCheckMiddleware, AdminCheckMiddleware
from handlers import user_router, admin_router

# ── Logging ───────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s : %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


async def main() -> None:
    # Initialisation de la BDD
    init_db()
    logger.info("Base de données prête.")

    # Création du bot
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )

    # Dispatcher avec stockage en mémoire (remplacer par Redis en production)
    dp = Dispatcher(storage=MemoryStorage())

    # ── Middlewares ────────────────────────────────────────────────────────────
    dp.message.middleware(BanCheckMiddleware())
    dp.callback_query.middleware(BanCheckMiddleware())
    dp.message.middleware(AdminCheckMiddleware())
    dp.callback_query.middleware(AdminCheckMiddleware())

    # ── Routeurs ───────────────────────────────────────────────────────────────
    dp.include_router(admin_router)   # Admin en premier pour priorité
    dp.include_router(user_router)

    # ── Démarrage ──────────────────────────────────────────────────────────────
    logger.info("Démarrage du bot en mode polling...")
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())
