"""
Handlers administrateur : panneau complet de gestion.
"""
from __future__ import annotations

import logging

from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import Message, CallbackQuery

import database as db
from config import ADMIN_IDS
from keyboards import (
    admin_panel_keyboard, channels_admin_keyboard, images_admin_keyboard,
    review_keyboard, admins_admin_keyboard, back_to_admin,
)
from utils import broadcast_message

logger = logging.getLogger(__name__)
router = Router()


# ── FSM ───────────────────────────────────────────────────────────────────────

class AdminFSM(StatesGroup):
    waiting_channel_id    = State()
    waiting_channel_title = State()
    waiting_channel_url   = State()
    waiting_image_key     = State()
    waiting_image_file    = State()
    waiting_broadcast     = State()
    waiting_ban_id        = State()
    waiting_ban_reason    = State()
    waiting_add_admin     = State()
    waiting_remove_admin  = State()
    waiting_pred_category = State()
    waiting_pred_content  = State()
    waiting_pred_image    = State()
    waiting_reject_note   = State()


def _temp(key: str) -> str:
    return f"admin_tmp_{key}"


# ── Filtre admin ──────────────────────────────────────────────────────────────

def is_admin_user(user_id: int) -> bool:
    return db.is_admin(user_id, ADMIN_IDS)


# ── /admin ────────────────────────────────────────────────────────────────────

@router.message(Command("admin"))
async def cmd_admin(message: Message) -> None:
    if not is_admin_user(message.from_user.id):
        await message.answer("⛔ Accès refusé.")
        return
    await message.answer(
        "🔧 <b>Panneau Administrateur</b>\n\nChoisissez une action :",
        reply_markup=admin_panel_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "admin_panel")
async def cb_admin_panel(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id):
        await call.answer("⛔ Accès refusé.", show_alert=True)
        return
    await state.clear()
    await call.message.edit_text(
        "🔧 <b>Panneau Administrateur</b>\n\nChoisissez une action :",
        reply_markup=admin_panel_keyboard(),
        parse_mode="HTML",
    )


# ── Statistiques ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_stats")
async def cb_stats(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id):
        await call.answer("⛔", show_alert=True); return
    s = db.get_stats()
    await call.message.edit_text(
        f"📊 <b>Statistiques</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total utilisateurs : <b>{s['total']}</b>\n"
        f"✅ Comptes actifs     : <b>{s['active']}</b>\n"
        f"⛔ Bannis            : <b>{s['banned']}</b>\n"
        f"⏳ En attente promo  : <b>{s['pending_promo']}</b>\n"
        f"⏳ En attente dépôt  : <b>{s['pending_deposit']}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━",
        reply_markup=back_to_admin(),
        parse_mode="HTML",
    )


# ── Canaux ────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_channels")
async def cb_channels(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    await call.message.edit_text(
        "📢 <b>Gestion des canaux</b>",
        reply_markup=channels_admin_keyboard(),
        parse_mode="HTML",
    )


@router.callback_query(F.data == "add_channel")
async def cb_add_channel(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_channel_id)
    await call.message.edit_text(
        "📢 Envoyez le <b>chat_id</b> du canal (ex: <code>@moncanal</code> ou <code>-1001234567890</code>) :",
        parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_channel_id)
async def receive_channel_id(message: Message, state: FSMContext) -> None:
    await state.update_data(channel_id=message.text.strip())
    await state.set_state(AdminFSM.waiting_channel_title)
    await message.answer("✏️ Entrez le <b>titre</b> du canal :", parse_mode="HTML")


@router.message(AdminFSM.waiting_channel_title)
async def receive_channel_title(message: Message, state: FSMContext) -> None:
    await state.update_data(channel_title=message.text.strip())
    await state.set_state(AdminFSM.waiting_channel_url)
    await message.answer("🔗 Entrez le <b>lien d'invitation</b> (https://t.me/...) :", parse_mode="HTML")


@router.message(AdminFSM.waiting_channel_url)
async def receive_channel_url(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    db.add_channel(data["channel_id"], data["channel_title"], message.text.strip())
    await state.clear()
    await message.answer(
        f"✅ Canal <b>{data['channel_title']}</b> ajouté avec succès !",
        reply_markup=back_to_admin(), parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("del_channel_"))
async def cb_delete_channel(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    chat_id = call.data.replace("del_channel_", "")
    db.remove_channel(chat_id)
    await call.answer("✅ Canal supprimé.")
    await call.message.edit_text(
        "📢 <b>Gestion des canaux</b>",
        reply_markup=channels_admin_keyboard(), parse_mode="HTML",
    )


# ── Images ────────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_images")
async def cb_images(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    await call.message.edit_text(
        "🖼 <b>Gestion des images</b>\n\nChoisissez l'image à remplacer :",
        reply_markup=images_admin_keyboard(), parse_mode="HTML",
    )


@router.callback_query(F.data.startswith("set_image_"))
async def cb_set_image(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    key = call.data.replace("set_image_", "")
    await state.update_data(image_key=key)
    await state.set_state(AdminFSM.waiting_image_file)
    await call.message.edit_text(
        f"📤 Envoyez la nouvelle image pour <b>{key}</b> :", parse_mode="HTML"
    )


@router.message(AdminFSM.waiting_image_file, F.photo)
async def receive_image_file(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    file_id = message.photo[-1].file_id
    db.set_bot_image(data["image_key"], file_id)
    await state.clear()
    await message.answer(
        f"✅ Image <b>{data['image_key']}</b> mise à jour !",
        reply_markup=back_to_admin(), parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_image_file)
async def image_wrong_format(message: Message) -> None:
    await message.answer("📸 Veuillez envoyer une <b>image</b>.", parse_mode="HTML")


# ── Promos en attente ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_pending_promos")
async def cb_pending_promos(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    promos = db.get_pending_promos()
    if not promos:
        await call.message.edit_text("✅ Aucune promo en attente.", reply_markup=back_to_admin())
        return
    await call.answer()
    for p in promos:
        name = p.get("full_name", "?")
        username = p.get("username") or "N/A"
        await call.message.answer_photo(
            photo=p["file_id"],
            caption=(
                f"📋 <b>Promo #{p['id']}</b>\n"
                f"👤 {name} (@{username})\n"
                f"🆔 ID: <code>{p['user_id']}</code>\n"
                f"📅 {p['submitted_at']}"
            ),
            reply_markup=review_keyboard("promo", p["id"]),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("approve_promo_"))
async def cb_approve_promo(call: CallbackQuery, bot: Bot) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    sub = db.get_promo_by_id(sub_id)
    if not sub:
        await call.answer("Introuvable."); return
    db.review_promo(sub_id, "approved", call.from_user.id)
    db.set_user_step(sub["user_id"], 1)  # Prêt pour l'étape dépôt

    # Notifier l'utilisateur et lui demander le dépôt
    from aiogram.fsm.storage.memory import MemoryStorage
    from handlers.user import prompt_deposit, DepositFSM

    # On crée un faux contexte pour envoyer le message de dépôt
    try:
        from aiogram.fsm.context import FSMContext
        # Envoyer simplement le message sans FSM (l'utilisateur sera guidé)
        file_id = db.get_bot_image("deposit")
        text = (
            "✅ <b>Votre inscription a été validée !</b>\n\n"
            "💰 Veuillez maintenant effectuer un dépôt minimum de :\n"
            "   • <b>2 000 FCFA</b>  ou\n"
            "   • <b>3 000 FCFA</b>\n\n"
            "📤 Envoyez une <b>capture d'écran</b> de votre dépôt dans ce chat."
        )
        if file_id:
            await bot.send_photo(chat_id=sub["user_id"], photo=file_id,
                                  caption=text, parse_mode="HTML")
        else:
            await bot.send_message(chat_id=sub["user_id"], text=text, parse_mode="HTML")
        db.set_user_step(sub["user_id"], 1)
    except Exception as exc:
        logger.error("Erreur notification promo : %s", exc)

    await call.answer("✅ Promo validée !")
    await call.message.edit_caption(
        caption=call.message.caption + "\n\n✅ <b>VALIDÉE</b>", parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("reject_promo_"))
async def cb_reject_promo_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    await state.update_data(reject_kind="promo", reject_sub_id=sub_id)
    await state.set_state(AdminFSM.waiting_reject_note)
    await call.message.answer("✏️ Entrez la raison du refus (ou tapez <code>-</code>) :", parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data.startswith("retry_promo_"))
async def cb_retry_promo(call: CallbackQuery, bot: Bot) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    sub = db.get_promo_by_id(sub_id)
    db.review_promo(sub_id, "rejected", call.from_user.id, "Capture invalide, veuillez renvoyer.")
    db.set_user_step(sub["user_id"], 1)
    try:
        await bot.send_message(
            chat_id=sub["user_id"],
            text="❌ Votre capture de code promo n'est pas claire.\n"
                 "Veuillez renvoyer une nouvelle capture montrant <b>clairement</b> le code utilisé.",
            parse_mode="HTML",
        )
    except Exception: pass
    await call.answer("🔁 Redemande envoyée.")
    await call.message.edit_caption(caption=call.message.caption + "\n\n🔁 <b>RENVOI DEMANDÉ</b>", parse_mode="HTML")


# ── Dépôts en attente ─────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_pending_deposits")
async def cb_pending_deposits(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    deposits = db.get_pending_deposits()
    if not deposits:
        await call.message.edit_text("✅ Aucun dépôt en attente.", reply_markup=back_to_admin())
        return
    await call.answer()
    for d in deposits:
        name = d.get("full_name", "?")
        username = d.get("username") or "N/A"
        await call.message.answer_photo(
            photo=d["file_id"],
            caption=(
                f"💰 <b>Dépôt #{d['id']}</b>\n"
                f"👤 {name} (@{username})\n"
                f"🆔 ID: <code>{d['user_id']}</code>\n"
                f"📅 {d['submitted_at']}"
            ),
            reply_markup=review_keyboard("deposit", d["id"]),
            parse_mode="HTML",
        )


@router.callback_query(F.data.startswith("approve_deposit_"))
async def cb_approve_deposit(call: CallbackQuery, bot: Bot) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    sub = db.get_deposit_by_id(sub_id)
    if not sub:
        await call.answer("Introuvable."); return
    db.review_deposit(sub_id, "approved", call.from_user.id)

    from handlers.user import activate_account
    await activate_account(bot, sub["user_id"])

    await call.answer("✅ Dépôt validé, compte activé !")
    await call.message.edit_caption(
        caption=call.message.caption + "\n\n✅ <b>VALIDÉ – COMPTE ACTIVÉ</b>", parse_mode="HTML"
    )


@router.callback_query(F.data.startswith("reject_deposit_"))
async def cb_reject_deposit_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    await state.update_data(reject_kind="deposit", reject_sub_id=sub_id)
    await state.set_state(AdminFSM.waiting_reject_note)
    await call.message.answer("✏️ Raison du refus (ou <code>-</code>) :", parse_mode="HTML")
    await call.answer()


@router.callback_query(F.data.startswith("retry_deposit_"))
async def cb_retry_deposit(call: CallbackQuery, bot: Bot) -> None:
    if not is_admin_user(call.from_user.id): return
    sub_id = int(call.data.split("_")[-1])
    sub = db.get_deposit_by_id(sub_id)
    db.review_deposit(sub_id, "rejected", call.from_user.id, "Capture invalide.")
    db.set_user_step(sub["user_id"], 1)
    try:
        await bot.send_message(
            chat_id=sub["user_id"],
            text="❌ La capture de dépôt n'est pas valide.\n"
                 "Veuillez renvoyer une nouvelle preuve de dépôt.",
            parse_mode="HTML",
        )
    except Exception: pass
    await call.answer("🔁 Redemande envoyée.")
    await call.message.edit_caption(caption=call.message.caption + "\n\n🔁 <b>RENVOI DEMANDÉ</b>", parse_mode="HTML")


# ── Note de refus (shared FSM state) ─────────────────────────────────────────

@router.message(AdminFSM.waiting_reject_note)
async def receive_reject_note(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    note = message.text.strip() if message.text.strip() != "-" else ""
    kind = data["reject_kind"]
    sub_id = data["reject_sub_id"]
    await state.clear()

    if kind == "promo":
        sub = db.get_promo_by_id(sub_id)
        db.review_promo(sub_id, "rejected", message.from_user.id, note)
        db.set_user_step(sub["user_id"], 0)
        notif = f"❌ Votre capture de code promo a été refusée.\n{('Raison : ' + note) if note else ''}\nVeuillez recommencer avec /start."
    else:
        sub = db.get_deposit_by_id(sub_id)
        db.review_deposit(sub_id, "rejected", message.from_user.id, note)
        db.set_user_step(sub["user_id"], 1)
        notif = f"❌ Votre preuve de dépôt a été refusée.\n{('Raison : ' + note) if note else ''}\nVeuillez renvoyer une capture valide."

    try:
        await bot.send_message(chat_id=sub["user_id"], text=notif, parse_mode="HTML")
    except Exception: pass

    await message.answer("✅ Refus enregistré et utilisateur notifié.", reply_markup=back_to_admin())


# ── Broadcast ─────────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_broadcast")
async def cb_broadcast_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_broadcast)
    await call.message.edit_text(
        "📣 <b>Diffusion</b>\n\nEntrez le message à envoyer à <b>tous les membres actifs</b> :",
        parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_broadcast)
async def receive_broadcast(message: Message, state: FSMContext, bot: Bot) -> None:
    await state.clear()
    await message.answer("⏳ Diffusion en cours...")
    count = await broadcast_message(bot, message.text or message.caption or "", message.from_user.id)
    await message.answer(f"✅ Message envoyé à <b>{count}</b> utilisateurs.", reply_markup=back_to_admin(), parse_mode="HTML")


# ── Bannissement ──────────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_ban")
async def cb_ban_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_ban_id)
    await call.message.edit_text("🆔 Entrez l'<b>ID Telegram</b> de l'utilisateur à bannir :", parse_mode="HTML")


@router.message(AdminFSM.waiting_ban_id)
async def receive_ban_id(message: Message, state: FSMContext) -> None:
    try:
        uid = int(message.text.strip())
    except ValueError:
        await message.answer("❌ ID invalide. Entrez un nombre entier.")
        return
    await state.update_data(ban_user_id=uid)
    await state.set_state(AdminFSM.waiting_ban_reason)
    await message.answer("✏️ Raison du bannissement (ou <code>-</code>) :", parse_mode="HTML")


@router.message(AdminFSM.waiting_ban_reason)
async def receive_ban_reason(message: Message, state: FSMContext, bot: Bot) -> None:
    data = await state.get_data()
    reason = message.text.strip() if message.text.strip() != "-" else ""
    uid = data["ban_user_id"]
    db.ban_user(uid, reason)
    await state.clear()
    try:
        await bot.send_message(
            chat_id=uid,
            text=f"⛔ Votre compte a été suspendu.\n{('Raison : ' + reason) if reason else ''}",
        )
    except Exception: pass
    await message.answer(f"✅ Utilisateur <code>{uid}</code> banni.", reply_markup=back_to_admin(), parse_mode="HTML")


# ── Gestion des admins ────────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_admins")
async def cb_admins(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    admins = db.get_admins()
    lines = ["👥 <b>Administrateurs</b>\n"]
    for a in admins:
        lines.append(f"  • <code>{a['user_id']}</code> (ajouté le {a['added_at'][:10]})")
    await call.message.edit_text(
        "\n".join(lines) or "Aucun admin en base.",
        reply_markup=admins_admin_keyboard(), parse_mode="HTML",
    )


@router.callback_query(F.data == "add_admin")
async def cb_add_admin_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_add_admin)
    await call.message.edit_text("🆔 Entrez l'<b>ID Telegram</b> du nouvel admin :", parse_mode="HTML")


@router.message(AdminFSM.waiting_add_admin)
async def receive_add_admin(message: Message, state: FSMContext) -> None:
    try:
        uid = int(message.text.strip())
    except ValueError:
        await message.answer("❌ ID invalide."); return
    db.add_admin(uid, message.from_user.id)
    await state.clear()
    await message.answer(f"✅ Admin <code>{uid}</code> ajouté.", reply_markup=back_to_admin(), parse_mode="HTML")


@router.callback_query(F.data == "remove_admin")
async def cb_remove_admin_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_remove_admin)
    await call.message.edit_text("🆔 Entrez l'<b>ID</b> de l'admin à supprimer :", parse_mode="HTML")


@router.message(AdminFSM.waiting_remove_admin)
async def receive_remove_admin(message: Message, state: FSMContext) -> None:
    try:
        uid = int(message.text.strip())
    except ValueError:
        await message.answer("❌ ID invalide."); return
    db.remove_admin(uid)
    await state.clear()
    await message.answer(f"✅ Admin <code>{uid}</code> supprimé.", reply_markup=back_to_admin(), parse_mode="HTML")


# ── Ajout de prédictions ──────────────────────────────────────────────────────

@router.callback_query(F.data == "admin_add_pred")
async def cb_add_pred_start(call: CallbackQuery, state: FSMContext) -> None:
    if not is_admin_user(call.from_user.id): return
    await state.set_state(AdminFSM.waiting_pred_category)
    from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⚽ Football",  callback_data="pred_cat_football")],
        [InlineKeyboardButton(text="🚀 Lucky Jet", callback_data="pred_cat_lucky_jet")],
        [InlineKeyboardButton(text="✈️ Aviator",   callback_data="pred_cat_aviator")],
    ])
    await call.message.edit_text("Choisissez la catégorie :", reply_markup=kb)


@router.callback_query(F.data.startswith("pred_cat_"))
async def cb_pred_category(call: CallbackQuery, state: FSMContext) -> None:
    cat = call.data.replace("pred_cat_", "")
    await state.update_data(pred_category=cat)
    await state.set_state(AdminFSM.waiting_pred_content)
    await call.message.edit_text(
        f"✏️ Entrez le contenu de la prédiction <b>{cat}</b>\n"
        "(Vous pouvez utiliser du HTML : <b>gras</b>, <i>italique</i>, <code>code</code>)",
        parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_pred_content)
async def receive_pred_content(message: Message, state: FSMContext) -> None:
    await state.update_data(pred_content=message.text)
    await state.set_state(AdminFSM.waiting_pred_image)
    await message.answer(
        "📸 Envoyez une image pour accompagner la prédiction\n"
        "ou tapez <code>skip</code> pour ignorer.",
        parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_pred_image, F.photo)
async def receive_pred_image(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    file_id = message.photo[-1].file_id
    pred_id = db.add_prediction(
        data["pred_category"], data["pred_content"],
        file_id, message.from_user.id
    )
    await state.clear()
    await message.answer(
        f"✅ Prédiction #{pred_id} ajoutée avec image !",
        reply_markup=back_to_admin(), parse_mode="HTML",
    )


@router.message(AdminFSM.waiting_pred_image)
async def receive_pred_no_image(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    pred_id = db.add_prediction(
        data["pred_category"], data["pred_content"],
        None, message.from_user.id
    )
    await state.clear()
    await message.answer(
        f"✅ Prédiction #{pred_id} ajoutée sans image.",
        reply_markup=back_to_admin(), parse_mode="HTML",
    )


# ── Historique des validations ────────────────────────────────────────────────

@router.callback_query(F.data == "admin_history")
async def cb_history(call: CallbackQuery) -> None:
    if not is_admin_user(call.from_user.id): return
    with db.get_conn() as conn:
        cur = conn.cursor()
        cur.execute(
            """SELECT 'promo' as kind, id, user_id, status, reviewed_at
               FROM promo_submissions WHERE status != 'pending'
               UNION ALL
               SELECT 'depot', id, user_id, status, reviewed_at
               FROM deposit_submissions WHERE status != 'pending'
               ORDER BY reviewed_at DESC LIMIT 20"""
        )
        rows = [dict(r) for r in cur.fetchall()]

    if not rows:
        await call.message.edit_text("Aucun historique.", reply_markup=back_to_admin()); return

    lines = ["📜 <b>Historique des 20 dernières validations</b>\n"]
    for r in rows:
        emoji = "✅" if r["status"] == "approved" else "❌"
        kind_label = "Promo" if r["kind"] == "promo" else "Dépôt"
        date = (r["reviewed_at"] or "")[:16]
        lines.append(f"{emoji} {kind_label} #{r['id']} — user <code>{r['user_id']}</code> — {date}")

    await call.message.edit_text(
        "\n".join(lines), reply_markup=back_to_admin(), parse_mode="HTML"
    )
