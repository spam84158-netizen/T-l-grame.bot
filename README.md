# 🤖 Bot Telegram Premium – Prédictions Football / Lucky Jet / Aviator

Bot Telegram complet développé avec **aiogram 3** et **SQLite/MySQL**.

---

## 📁 Architecture du projet

```
telegram_bot/
├── main.py                 # Point d'entrée
├── config.py               # Configuration centralisée
├── database.py             # Gestionnaire BDD (SQLite / MySQL)
├── setup.py                # Script d'initialisation
├── requirements.txt        # Dépendances Python
├── .env.example            # Modèle de variables d'environnement
├── handlers/
│   ├── __init__.py         # Export des routeurs
│   ├── user.py             # Handlers utilisateur (inscription, menu, prédictions)
│   └── admin.py            # Handlers admin (panneau complet)
├── keyboards/
│   └── __init__.py         # Tous les claviers inline et reply
├── middlewares/
│   └── __init__.py         # BanCheck + AdminCheck middlewares
├── utils/
│   └── __init__.py         # Utilitaires (images, canaux, générateurs)
└── assets/
    └── images/             # Dossier pour stocker les images locales
```

---

## ⚙️ Installation

### 1. Prérequis

- Python **3.11+**
- Un bot créé via [@BotFather](https://t.me/BotFather)
- Le bot doit être **administrateur** dans tous les canaux partenaires

### 2. Cloner / copier le projet

```bash
cd telegram_bot
```

### 3. Créer un environnement virtuel

```bash
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows
```

### 4. Installer les dépendances

```bash
pip install -r requirements.txt
```

Pour MySQL (optionnel) :

```bash
pip install mysql-connector-python
```

### 5. Configurer les variables d'environnement

```bash
cp .env.example .env
nano .env   # ou ouvrez avec votre éditeur
```

Remplissez :

| Variable      | Description                                      |
|---------------|--------------------------------------------------|
| `BOT_TOKEN`   | Token obtenu via @BotFather                      |
| `ADMIN_IDS`   | Vos ID Telegram (séparés par virgule)            |
| `DB_TYPE`     | `sqlite` (défaut) ou `mysql`                     |
| `DB_PATH`     | Chemin du fichier SQLite (ex: `bot_database.db`) |

### 6. Initialiser la base de données

```bash
python setup.py
```

### 7. Lancer le bot

```bash
python main.py
```

---

## 🔧 Panneau Administrateur

Envoyez `/admin` dans Telegram pour accéder au panneau.

### Fonctions disponibles

| Fonction                  | Description                                        |
|---------------------------|----------------------------------------------------|
| 📋 Promos en attente      | Voir et valider/refuser les captures de code promo |
| 💰 Dépôts en attente      | Valider ou refuser les preuves de dépôt            |
| 📢 Gérer les canaux       | Ajouter / supprimer des canaux partenaires         |
| 🖼 Gérer les images       | Remplacer les images de chaque écran               |
| 📊 Statistiques           | Total membres, actifs, bannis, en attente          |
| 📣 Diffusion              | Envoyer un message à tous les membres actifs       |
| 👥 Gérer les admins       | Ajouter / supprimer des administrateurs            |
| ⛔ Bannir                 | Suspendre un compte utilisateur                    |
| 📜 Historique             | 20 dernières validations                           |
| ➕ Ajouter prédiction     | Publier une prédiction manuelle avec image         |

---

## 🖼 Gestion des images

Chaque écran du bot dispose d'une image configurable **sans modifier le code** :

| Clé          | Écran correspondant           |
|--------------|-------------------------------|
| `welcome`    | Étape 1 – Rejoindre les canaux |
| `promo`      | Étape 2 – Code promo           |
| `deposit`    | Étape 3 – Dépôt                |
| `activated`  | Activation du compte           |
| `football`   | Section Football               |
| `lucky_jet`  | Section Lucky Jet              |
| `aviator`    | Section Aviator                |
| `main_menu`  | Menu principal                 |

Pour remplacer une image : `/admin` → 🖼 Gérer les images → choisir la clé → envoyer la nouvelle image.

---

## 🔄 Flux d'inscription utilisateur

```
/start
  │
  ├─ Rejoindre tous les canaux → ✅ Confirmer
  │
  ├─ Envoyer capture code promo
  │     └─ Admin : valider / refuser / redemander
  │
  ├─ Envoyer preuve de dépôt (2000 ou 3000 FCFA)
  │     └─ Admin : valider / refuser / redemander
  │
  └─ ✅ Compte activé → Menu principal débloqué
```

---

## 📊 Base de données – Tables

| Table                  | Contenu                                    |
|------------------------|--------------------------------------------|
| `users`                | Profils et états d'inscription             |
| `channels`             | Canaux partenaires                         |
| `promo_submissions`    | Captures code promo                        |
| `deposit_submissions`  | Preuves de dépôt                           |
| `predictions`          | Prédictions manuelles admin                |
| `bot_images`           | File IDs des images par écran              |
| `admins`               | Administrateurs supplémentaires            |
| `broadcast_log`        | Historique des diffusions                  |

---

## 🚀 Production (recommandations)

- **Webhook** plutôt que polling (remplacer `start_polling` par `start_webhook`)
- **Redis** pour le stockage FSM (`aiogram[redis]`)
- **Systemd** ou **Docker** pour garder le bot actif
- **MySQL** pour une meilleure performance à grande échelle

### Exemple systemd (`/etc/systemd/system/telegram-bot.service`)

```ini
[Unit]
Description=Telegram Premium Bot
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/telegram_bot
ExecStart=/home/ubuntu/telegram_bot/venv/bin/python main.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable telegram-bot
sudo systemctl start telegram-bot
sudo journalctl -u telegram-bot -f
```

---

## ⚠️ Important

- Le bot doit être **administrateur** dans chaque canal partenaire pour vérifier l'adhésion des utilisateurs
- Pour les canaux privés, utilisez l'ID numérique (ex: `-1001234567890`) et non le @username
- Les signaux Lucky Jet et Aviator sont **illustratifs** — aucun gain n'est garanti
