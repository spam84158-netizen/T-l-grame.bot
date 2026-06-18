"""
Handlers utilisateur : /start, étapes d'inscription, menu principal, prédictions.
"""
from __future__ import annotations

import logging

from aiogram import Router, F, Bot
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import database as db
from keyboards import (
    channels_keyboard, main_menu_keyboard, back_to_menu,
    predictions_nav, account_keyboard, support_keyboard,
)
from utils import (
    send_image_or_text, check_channels_membership,
    generate_football_prediction, generate_lucky_jet_signal,
    generate_aviator_signal,
)

logger = logging.getLogger(__name__)
router = Router()


# ── FSM States ────────────────────────────────────────────────────────────────

class RegistrationFSM(StatesGroup):
    waiting_promo_screenshot  = State()
    waiting_deposit_screenshot = State()


# ── /start ────────────────────────────────────────────────────────────────────

@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    user = message.from_user
    db.upsert_user(user.id, user.username, user.full_name)
    await state.clear()

    record = db.get_user(user.id)

    # Compte déjà actif
    if record and record["is_active"]:
        img = db.get_bot_image("main_menu")
        if img:
            await message.answer_photo(
                photo=img,
                caption=(
                    f"👋 Bon retour, <b>{user.full_name}</b> !\n\n"
                    "Choisissez une option dans le menu ci-dessous :"
                ),
                reply_markup=main_menu_keyboard(),
                parse_mode="HTML",
            )
        else:
            await message.answer(
                f"👋 Bon retour, <b>{user.full_name}</b> !\n\n"
                "Choisissez une option dans le menu ci-dessous :",
                reply_markup=main_menu_keyboard(),
                parse_mode="HTML",
            )
        return

    # Reprendre à l'étape en cours
    step = record["step"] if record else 0
    if step == 0:
        await _show_step1(message)
    elif step == 1:
        await _show_step2(message, state)
    elif step == 2:
        await message.answer(
            "⏳ Votre capture de code promo est en cours de vérification par notre équipe.\n"
            "Vous recevrez une notification dès que ce sera traité.",
            parse_mode="HTML",
        )
    elif step == 3:
        await message.answer(
            "⏳ Votre preuve de dépôt est en cours de vérification.\n"
            "Vous recevrez une notification dès validation.",
            parse_mode="HTML",
        )


async def _show_step1(message: Message) -> None:
    channels = db.get_channels()
    if not channels:
        await message.answer(
            "ℹ️ Aucun canal partenaire configuré pour l'instant.\n"
            "Revenez plus tard.",
            parse_mode="HTML",
        )
        return

    await send_image_or_text(
        message,
        "welcome",
        (
            "👋 <b>Bienvenue !</b>\n\n"
            "Pour accéder aux prédictions premium, veuillez rejoindre\n"
            "<b>tous nos canaux partenaires</b> ci-dessous.\n\n"
            "Une fois tous les canaux rejoints, cliquez sur <b>✅ Confirmer l'adhésion</b>."
        ),
        reply_markup=channels_keyboard(),
    )


async def _show_step2(message: Message, state: FSMContext) -> None:
    await state.set_state(RegistrationFSM.waiting_promo_screenshot)
    await send_image_or_text(
        message,
        "promo",
        (
            "✅ <b>Étape 2 – Code promo</b>\n\n"
            "📋 <b>Comment s'inscrire avec notre code promo :</b>\n\n"
            "1️⃣ Rendez-vous sur la plateforme partenaire.\n"
            "2️⃣ Créez un nouveau compte.\n"
            "3️⃣ Dans le champ « Code promo », entrez notre code exclusif.\n"
            "4️⃣ Prenez une <b>capture d'écran</b> montrant clairement le code utilisé.\n"
            "5️⃣ Envoyez la capture ici.\n\n"
            "📤 <b>Envoyez maintenant votre capture d'écran.</b>"
        ),
    )


# ── Callback : confirmation des canaux ───────────────────────────────────────

@router.callback_query(F.data == "confirm_channels")
async def cb_confirm_channels(call: CallbackQuery, bot: Bot, state: FSMContext) -> None:
    missing = await check_channels_membership(bot, call.from_user.id)

    if missing:
        channels = db.get_channels()
        missing_names = [ch["title"] for ch in channels if ch["chat_id"] in missing]
        names_text = "\n".join(f"  • {n}" for n in missing_names)
        await call.message.edit_caption(
            caption=(
                "❌ <b>Vous n'avez pas encore rejoint tous les canaux.</b>\n\n"
                f"Canaux manquants :\n{names_text}\n\n"
                "Rejoignez-les puis cliquez à nouveau sur <b>✅ Confirmer l'adhésion</b>."
            ),
            reply_markup=channels_keyboard(missing_only=True, missing_ids=missing),
            parse_mode="HTML",
        ) if call.message.photo else await call.message.edit_text(
            text=(
                "❌ <b>Vous n'avez pas encore rejoint tous les canaux.</b>\n\n"
                f"Canaux manquants :\n{names_text}\n\n"
                "Rejoignez-les puis cliquez à nouveau sur <b>✅ Confirmer l'adhésion</b>."
            ),
            reply_markup=channels_keyboard(missing_only=True, missing_ids=missing),
            parse_mode="HTML",
        )
        await call.answer("❌ Canaux manquants.", show_alert=True)
        return

    # Tous les canaux rejoints → étape 1 validée
    db.set_user_step(call.from_user.id, 1)
    await call.answer("✅ Parfait !", show_alert=False)
    await _show_step2(call.message, state)


# ── Étape 2 : réception de la capture promo ──────────────────────────────────

@router.message(RegistrationFSM.waiting_promo_screenshot, F.photo)
async def receive_promo_screenshot(message: Message, state: FSMContext) -> None:
    file_id = message.photo[-1].file_id
    sub_id = db.add_promo_submission(message.from_user.id, file_id)
    db.set_user_step(message.from_user.id, 2)
    await state.clear()

    await message.answer(
        "📨 <b>Capture reçue !</b>\n\n"
        "Notre équipe va vérifier votre inscription sous peu.\n"
        "Vous recevrez une notification dès validation. ✅\n\n"
        f"<i>Référence : #{sub_id}</i>",
        parse_mode="HTML",
    )


@router.message(RegistrationFSM.waiting_promo_screenshot)
async def promo_wrong_format(message: Message) -> None:
    await message.answer(
        "📸 Veuillez envoyer une <b>capture d'écran</b> (image) montrant le code promo utilisé.",
        parse_mode="HTML",
    )


# ── Étape 3 : réception de la preuve de dépôt ────────────────────────────────

class DepositFSM(StatesGroup):
    waiting_deposit_screenshot = State()


async def prompt_deposit(message: Message, state: FSMContext) -> None:
    """Appelée par l'admin après validation de la promo."""
    await state.set_state(DepositFSM.waiting_deposit_screenshot)
    await send_image_or_text(
        message,
        "deposit",
        (
            "✅ <b>Étape 3 – Dépôt</b>\n\n"
            "💰 Effectuez un dépôt minimum de :\n"
            "   • <b>2 000 FCFA</b>  ou\n"
            "   • <b>3 000 FCFA</b>\n\n"
            "📤 Envoyez ensuite une <b>capture d'écran</b> prouvant votre dépôt."
        ),
    )


@router.message(DepositFSM.waiting_deposit_screenshot, F.photo)
async def receive_deposit_screenshot(message: Message, state: FSMContext) -> None:
    file_id = message.photo[-1].file_id
    sub_id = db.add_deposit_submission(message.from_user.id, file_id)
    db.set_user_step(message.from_user.id, 3)
    await state.clear()

    await message.answer(
        "📨 <b>Preuve de dépôt reçue !</b>\n\n"
        "Notre équipe va valider votre dépôt très prochainement.\n"
        "Vous recevrez une notification de confirmation. ✅\n\n"
        f"<i>Référence : #{sub_id}</i>",
        parse_mode="HTML",
    )


@router.message(DepositFSM.waiting_deposit_screenshot)
async def deposit_wrong_format(message: Message) -> None:
    await message.answer(
        "📸 Veuillez envoyer une <b>capture d'écran</b> (image) de votre dépôt.",
        parse_mode="HTML",
    )


# ── Activation du compte ──────────────────────────────────────────────────────

async def activate_account(bot: Bot, user_id: int) -> None:
    """Appelée par l'admin après validation du dépôt."""
    db.activate_user(user_id)
    user_record = db.get_user(user_id)
    name = user_record.get("full_name", "utilisateur") if user_record else "utilisateur"

    file_id = db.get_bot_image("activated")
    caption = (
        f"🎉 <b>Félicitations, {name} !</b>\n\n"
        "✅ Votre compte a été <b>activé</b> avec succès.\n\n"
        "Vous avez maintenant accès à :\n"
        "  ⚽ Prédictions Football\n"
        "  🚀 Signaux Lucky Jet\n"
        "  ✈️ Signaux Aviator\n\n"
        "Utilisez le menu ci-dessous pour commencer. 🏆"
    )
    try:
        if file_id:
            await bot.send_photo(
                chat_id=user_id, photo=file_id, caption=caption,
                reply_markup=main_menu_keyboard(), parse_mode="HTML"
            )
        else:
            await bot.send_message(
                chat_id=user_id, text=caption,
                reply_markup=main_menu_keyboard(), parse_mode="HTML"
            )
    except Exception as exc:
        logger.error("Impossible d'envoyer la notification d'activation à %s : %s", user_id, exc)


# ── Menu principal (reply keyboard) ──────────────────────────────────────────

def _require_active(func):
    """Décorateur simple vérifiant que le compte est actif."""
    import functools

    @functools.wraps(func)
    async def wrapper(message: Message, **kwargs):
        record = db.get_user(message.from_user.id)
        if not record or not record["is_active"]:
            await message.answer(
                "🔒 Vous devez compléter l'inscription pour accéder à cette section.\n"
                "Tapez /start pour reprendre.",
                parse_mode="HTML",
            )
            return
        return await func(message, **kwargs)

    return wrapper


@router.message(F.text == "⚽ Football")
@_require_active
async def menu_football(message: Message) -> None:
    prediction = generate_football_prediction()
    img = db.get_bot_image("football")

    # Chercher une prédiction admin en base
    preds = db.get_predictions("football", limit=1)
    if preds:
        pred = preds[0]
        content = pred["content"]
        img = pred.get("image_file_id") or img
        if img:
            await message.answer_photo(
                photo=img, caption=content,
                reply_markup=predictions_nav("football"), parse_mode="HTML"
            )
        else:
            await message.answer(content, reply_markup=predictions_nav("football"), parse_mode="HTML")
        return

    if img:
        await message.answer_photo(
            photo=img, caption=prediction,
            reply_markup=predictions_nav("football"), parse_mode="HTML"
        )
    else:
        await message.answer(prediction, reply_markup=predictions_nav("football"), parse_mode="HTML")


@router.message(F.text == "🚀 Lucky Jet")
@_require_active
async def menu_lucky_jet(message: Message) -> None:
    signal = generate_lucky_jet_signal()
    img = db.get_bot_image("lucky_jet")

    preds = db.get_predictions("lucky_jet", limit=1)
    if preds:
        pred = preds[0]
        signal = pred["content"]
        img = pred.get("image_file_id") or img

    if img:
        await message.answer_photo(
            photo=img, caption=signal,
            reply_markup=predictions_nav("lucky_jet"), parse_mode="HTML"
        )
    else:
        await message.answer(signal, reply_markup=predictions_nav("lucky_jet"), parse_mode="HTML")


@router.message(F.text == "✈️ Aviator")
@_require_active
async def menu_aviator(message: Message) -> None:
    signal = generate_aviator_signal()
    img = db.get_bot_image("aviator")

    preds = db.get_predictions("aviator", limit=1)
    if preds:
        pred = preds[0]
        signal = pred["content"]
        img = pred.get("image_file_id") or img

    if img:
        await message.answer_photo(
            photo=img, caption=signal,
            reply_markup=predictions_nav("aviator"), parse_mode="HTML"
        )
    else:
        await message.answer(signal, reply_markup=predictions_nav("aviator"), parse_mode="HTML")


@router.message(F.text == "👤 Mon Compte")
@_require_active
async def menu_account(message: Message) -> None:
    record = db.get_user(message.from_user.id)
    user = message.from_user
    activated = record.get("activated_at", "N/A") if record else "N/A"

    await message.answer(
        f"👤 <b>Mon Compte</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"🆔 ID : <code>{user.id}</code>\n"
        f"👤 Nom : <b>{user.full_name}</b>\n"
        f"📛 Username : @{user.username or 'N/A'}\n"
        f"✅ Statut : <b>Actif</b>\n"
        f"📅 Activé le : <i>{activated}</i>\n"
        f"━━━━━━━━━━━━━━━━━━━━",
        reply_markup=account_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "💬 Support")
@_require_active
async def menu_support(message: Message) -> None:
    await message.answer(
        "💬 <b>Support</b>\n\n"
        "Notre équipe est disponible 7j/7.\n"
        "Cliquez sur le bouton ci-dessous pour nous contacter.",
        reply_markup=support_keyboard(),
        parse_mode="HTML",
    )


@router.message(F.text == "📜 Historique")
@_require_active
async def menu_history(message: Message) -> None:
    user_id = message.from_user.id
    football = db.get_predictions("football", limit=3)
    lj = db.get_predictions("lucky_jet", limit=3)
    av = db.get_predictions("aviator", limit=3)

    lines = ["📜 <b>Historique des dernières prédictions</b>\n"]

    if football:
        lines.append("⚽ <b>Football</b>")
        for p in football:
            lines.append(f"  • {p['created_at'][:16]}")
    if lj:
        lines.append("\n🚀 <b>Lucky Jet</b>")
        for p in lj:
            lines.append(f"  • {p['created_at'][:16]}")
    if av:
        lines.append("\n✈️ <b>Aviator</b>")
        for p in av:
            lines.append(f"  • {p['created_at'][:16]}")

    if not (football or lj or av):
        lines.append("Aucune prédiction disponible pour l'instant.")

    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=back_to_menu())


# ── Callbacks de navigation ───────────────────────────────────────────────────

@router.callback_query(F.data == "main_menu")
async def cb_main_menu(call: CallbackQuery) -> None:
    await call.answer()
    record = db.get_user(call.from_user.id)
    if record and record["is_active"]:
        await call.message.answer(
            "🏠 Menu principal :", reply_markup=main_menu_keyboard()
        )
    else:
        await call.message.answer("Tapez /start pour continuer.")


@router.callback_query(F.data.startswith("pred_"))
async def cb_refresh_prediction(call: CallbackQuery) -> None:
    await call.answer("🔄 Actualisation...")
    category = call.data.split("_", 1)[1]

    if category == "football":
        content = generate_football_prediction()
        img_key = "football"
    elif category == "lucky_jet":
        content = generate_lucky_jet_signal()
        img_key = "lucky_jet"
    else:
        content = generate_aviator_signal()
        img_key = "aviator"

    preds = db.get_predictions(category, limit=1)
    if preds:
        content = preds[0]["content"]

    img = db.get_bot_image(img_key)
    if img and call.message.photo:
        await call.message.edit_caption(
            caption=content,
            reply_markup=predictions_nav(category),
            parse_mode="HTML",
        )
    else:
        await call.message.answer(
            content, reply_markup=predictions_nav(category), parse_mode="HTML"
        )
