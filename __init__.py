"""
Fonctions utilitaires : envoi d'images, vérification des canaux, génération de prédictions.
"""
from __future__ import annotations

import logging
import random
from datetime import datetime

from aiogram import Bot
from aiogram.types import Message, FSInputFile
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError

import database as db

logger = logging.getLogger(__name__)


# ── Envoi d'image avec fallback texte ────────────────────────────────────────

async def send_image_or_text(
    message: Message,
    image_key: str,
    caption: str,
    reply_markup=None,
) -> None:
    """Envoie une photo si l'administrateur en a défini une, sinon envoie du texte."""
    file_id = db.get_bot_image(image_key)
    try:
        if file_id:
            await message.answer_photo(
                photo=file_id,
                caption=caption,
                reply_markup=reply_markup,
                parse_mode="HTML",
            )
        else:
            await message.answer(caption, reply_markup=reply_markup, parse_mode="HTML")
    except TelegramBadRequest:
        await message.answer(caption, reply_markup=reply_markup, parse_mode="HTML")


# ── Vérification de l'appartenance aux canaux ─────────────────────────────────

async def check_channels_membership(bot: Bot, user_id: int) -> list[str]:
    """Retourne la liste des chat_id des canaux que l'utilisateur n'a pas rejoints."""
    channels = db.get_channels()
    missing: list[str] = []
    for ch in channels:
        try:
            member = await bot.get_chat_member(chat_id=ch["chat_id"], user_id=user_id)
            if member.status in ("left", "kicked", "banned"):
                missing.append(ch["chat_id"])
        except Exception as exc:
            logger.warning("Impossible de vérifier le canal %s : %s", ch["chat_id"], exc)
            missing.append(ch["chat_id"])
    return missing


# ── Génération de prédictions ─────────────────────────────────────────────────

_FOOTBALL_TEAMS = [
    ("FC Barcelone", "Real Madrid"),
    ("PSG", "Manchester City"),
    ("Bayern Munich", "Liverpool"),
    ("Chelsea", "Arsenal"),
    ("Juventus", "Inter Milan"),
    ("Borussia Dortmund", "Bayer Leverkusen"),
    ("Atletico Madrid", "Séville"),
    ("AS Monaco", "Olympique Lyonnais"),
    ("Napoli", "AC Milan"),
    ("Ajax", "Benfica"),
]

_FOOTBALL_MARKETS = [
    ("Double chance (1X)", "73"),
    ("Double chance (X2)", "70"),
    ("Plus de 1.5 buts", "82"),
    ("Plus de 2.5 buts", "67"),
    ("Moins de 4.5 buts", "79"),
    ("Moins de 5.5 buts", "85"),
    ("Les deux équipes marquent", "71"),
    ("Over 1.5", "83"),
    ("Over 2.5", "68"),
    ("Under 4.5", "77"),
    ("Under 5.5", "84"),
]

_RISK_LEVELS = ["Faible 🟢", "Moyen 🟡", "Élevé 🔴"]
_SCORES = ["1-0", "1-1", "2-1", "2-0", "2-2", "3-1", "1-2", "0-1", "3-2", "0-0"]

_ANALYSES = [
    "Les deux équipes sont en bonne forme. Attendez-vous à un match ouvert.",
    "Statistiquement, ce type de confrontation produit plus de 2 buts.",
    "L'équipe à domicile a une défense solide, peu de buts attendus.",
    "Histoirique récent : 4 des 5 derniers matchs avaient plus de 1.5 buts.",
    "Les deux attaques sont en feu cette saison. Méfiez-vous de l'over.",
    "La défense adverse concède en moyenne 1.8 but par match.",
    "Matchs serrés attendus, la double chance réduit le risque.",
    "L'équipe visiteuse marque à l'extérieur dans 70 % des cas.",
]


def generate_football_prediction() -> str:
    home, away = random.choice(_FOOTBALL_TEAMS)
    market, base_conf = random.choice(_FOOTBALL_MARKETS)
    confidence = int(base_conf) + random.randint(-5, 5)
    alt_market, alt_base = random.choice([m for m in _FOOTBALL_MARKETS if m[0] != market])
    alt_conf = int(alt_base) + random.randint(-5, 5)
    score = random.choice(_SCORES)
    analysis = random.choice(_ANALYSES)
    hour = f"{random.randint(13, 22):02d}:{random.choice(['00', '15', '30', '45'])}"
    risk = random.choice(_RISK_LEVELS)

    return (
        f"⚽ <b>PRÉDICTION FOOTBALL</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🏟 <b>Match :</b> {home} vs {away}\n"
        f"🕐 <b>Heure :</b> {hour}\n\n"
        f"🎯 <b>Pronostic principal :</b>\n"
        f"   <code>{market}</code>\n\n"
        f"📊 <b>Confiance :</b> {confidence} %\n"
        f"⚠️ <b>Risque :</b> {risk}\n\n"
        f"🔄 <b>Alternative :</b>\n"
        f"   <code>{alt_market}</code> — {alt_conf} %\n\n"
        f"🏅 <b>Score probable :</b> {score}\n\n"
        f"🔍 <b>Analyse :</b>\n"
        f"   <i>{analysis}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Pariez de façon responsable. Ne misez que ce que vous pouvez vous permettre de perdre.</i>"
    )


def generate_lucky_jet_signal() -> str:
    multiplier = round(random.uniform(1.3, 3.5), 2)
    confidence = random.randint(62, 85)
    risk_idx = 0 if multiplier < 1.8 else (1 if multiplier < 2.5 else 2)
    risk = _RISK_LEVELS[risk_idx]
    now = datetime.now()
    minute_offset = random.randint(1, 15)
    hour = now.hour
    minute = (now.minute + minute_offset) % 60
    tips = [
        "Utilisez toujours une gestion de bankroll stricte.",
        "Ne dépassez jamais 5 % de votre solde par signal.",
        "En cas de perte consécutive, faites une pause.",
        "Le martingale est risqué — préférez une mise fixe.",
    ]

    return (
        f"🚀 <b>SIGNAL LUCKY JET</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 <b>Heure :</b> {hour:02d}h{minute:02d}\n\n"
        f"🎯 <b>Sortie recommandée :</b>\n"
        f"   <code>x{multiplier:.2f}</code>\n\n"
        f"📊 <b>Confiance :</b> {confidence} %\n"
        f"⚠️ <b>Risque :</b> {risk}\n\n"
        f"💡 <b>Conseil :</b>\n"
        f"   <i>{random.choice(tips)}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Les signaux sont indicatifs. Aucun gain n'est garanti.</i>"
    )


def generate_aviator_signal() -> str:
    multiplier = round(random.uniform(1.5, 5.0), 2)
    confidence = random.randint(60, 82)
    risk_idx = 0 if multiplier < 2.0 else (1 if multiplier < 3.5 else 2)
    risk = _RISK_LEVELS[risk_idx]
    now = datetime.now()
    minute_offset = random.randint(1, 20)
    hour = now.hour
    minute = (now.minute + minute_offset) % 60
    tips = [
        "Utilisez toujours une gestion de bankroll.",
        "Encaissez tôt si vous êtes incertain.",
        "Ne chasez pas vos pertes.",
        "La patience est la clé d'une session rentable.",
    ]

    return (
        f"✈️ <b>SIGNAL AVIATOR</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🕐 <b>Heure :</b> {hour:02d}h{minute:02d}\n\n"
        f"🎯 <b>Sortie recommandée :</b>\n"
        f"   <code>x{multiplier:.2f}</code>\n\n"
        f"📊 <b>Confiance :</b> {confidence} %\n"
        f"⚠️ <b>Risque :</b> {risk}\n\n"
        f"💡 <b>Conseil :</b>\n"
        f"   <i>{random.choice(tips)}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"⚠️ <i>Les signaux sont indicatifs. Aucun gain n'est garanti.</i>"
    )


# ── Broadcast ────────────────────────────────────────────────────────────────

async def broadcast_message(bot: Bot, text: str, sent_by: int) -> int:
    users = db.get_all_active_users()
    count = 0
    for user in users:
        try:
            await bot.send_message(chat_id=user["user_id"], text=text, parse_mode="HTML")
            count += 1
        except (TelegramForbiddenError, TelegramBadRequest):
            pass
        except Exception as exc:
            logger.warning("Erreur broadcast vers %s : %s", user["user_id"], exc)
    db.log_broadcast(text, sent_by, count)
    return count
