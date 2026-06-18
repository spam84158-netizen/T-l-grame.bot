import os
from dotenv import load_dotenv

load_dotenv()

# ── Bot ──────────────────────────────────────────────────────────────────────
BOT_TOKEN: str = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN_HERE")
ADMIN_IDS: list[int] = list(map(int, os.getenv("ADMIN_IDS", "123456789").split(",")))

# ── Database ─────────────────────────────────────────────────────────────────
DB_TYPE: str = os.getenv("DB_TYPE", "sqlite")          # "sqlite" ou "mysql"
DB_PATH: str = os.getenv("DB_PATH", "bot_database.db") # SQLite uniquement
DB_HOST: str = os.getenv("DB_HOST", "localhost")
DB_PORT: int = int(os.getenv("DB_PORT", "3306"))
DB_NAME: str = os.getenv("DB_NAME", "telegram_bot")
DB_USER: str = os.getenv("DB_USER", "root")
DB_PASSWORD: str = os.getenv("DB_PASSWORD", "")

# ── Dépôts minimaux (FCFA) ────────────────────────────────────────────────────
MIN_DEPOSIT_1: int = int(os.getenv("MIN_DEPOSIT_1", "2000"))
MIN_DEPOSIT_2: int = int(os.getenv("MIN_DEPOSIT_2", "3000"))

# ── Chemins des images par défaut ────────────────────────────────────────────
IMAGES_DIR: str = "assets/images"

IMAGE_KEYS = [
    "welcome",       # Étape 1 – rejoindre les canaux
    "promo",         # Étape 2 – code promo
    "deposit",       # Étape 3 – dépôt
    "activated",     # Étape 4 – activation
    "football",      # Section football
    "lucky_jet",     # Section Lucky Jet
    "aviator",       # Section Aviator
    "main_menu",     # Menu principal
]
