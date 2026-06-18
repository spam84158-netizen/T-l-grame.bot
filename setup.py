"""
Script d'initialisation : ajoute des données de démarrage à la base.
Lancez une seule fois après la première installation.

Usage :
    python setup.py
"""
from __future__ import annotations

import sys
import os

# Assure l'import des modules du projet
sys.path.insert(0, os.path.dirname(__file__))

from database import init_db, add_channel, add_admin, set_bot_image
from config import ADMIN_IDS

def main() -> None:
    print("🚀 Initialisation de la base de données...")
    init_db()
    print("✅ Tables créées.")

    # ── Canaux partenaires de démonstration ───────────────────────────────────
    # Remplacez ces valeurs par vos vrais canaux.
    # chat_id : @username du canal ou son ID numérique (ex: -1001234567890)
    # IMPORTANT : le bot doit être administrateur du canal pour vérifier l'adhésion.
    demo_channels = [
        ("@votre_canal_1", "Canal Principal",   "https://t.me/votre_canal_1"),
        ("@votre_canal_2", "Canal VIP",          "https://t.me/votre_canal_2"),
        ("@votre_canal_3", "Canal Pronostics",   "https://t.me/votre_canal_3"),
    ]
    for chat_id, title, url in demo_channels:
        add_channel(chat_id, title, url)
        print(f"   📢 Canal ajouté : {title}")

    # ── Super-admins depuis config ─────────────────────────────────────────────
    for admin_id in ADMIN_IDS:
        if admin_id != 123456789:  # Ignorer la valeur de démo
            add_admin(admin_id, admin_id)
            print(f"   👤 Admin ajouté : {admin_id}")

    print("\n✅ Initialisation terminée !")
    print("\n📋 Prochaines étapes :")
    print("   1. Éditez .env avec votre BOT_TOKEN et vos ADMIN_IDS")
    print("   2. Assurez-vous que le bot est admin dans tous vos canaux")
    print("   3. Lancez le bot : python main.py")
    print("   4. Depuis Telegram, envoyez /admin pour accéder au panneau")
    print("   5. Utilisez le panneau pour personnaliser les images\n")


if __name__ == "__main__":
    main()
