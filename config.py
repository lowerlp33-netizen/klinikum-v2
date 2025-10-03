# Discord Bot Konfiguration für Klinikum Hamburg
import os
from dotenv import load_dotenv

# Lade Umgebungsvariablen aus .env Datei
load_dotenv()

# Bot Token aus .env
BOT_TOKEN = os.getenv('DISCORD_BOT_TOKEN')

# Channel IDs aus .env
RECHNUNG_CHANNEL_ID = int(os.getenv('RECHNUNG_CHANNEL_ID', '1372273661104492615'))
print(f"🔧 Config geladen: RECHNUNG_CHANNEL_ID = {RECHNUNG_CHANNEL_ID}")

# User IDs aus .env
FIRMENKONTO_USER_ID = int(os.getenv('FIRMENKONTO_USER_ID'))

# Farben aus .env (konvertiere zu Hex)
KLINIKUM_COLOR = int(os.getenv('KLINIKUM_COLOR'), 16)
DISCORD_BLUE = int(os.getenv('DISCORD_BLUE'), 16)

# Banner URL aus .env
BANNER_URL = os.getenv('BANNER_URL')

# E-Mail Konfiguration aus .env
EMAIL_ADDRESS = os.getenv('EMAIL_ADDRESS')
EMAIL_PASSWORD = os.getenv('EMAIL_PASSWORD')

# Discord OAuth2 Konfiguration aus .env
DISCORD_CLIENT_ID = os.getenv('DISCORD_CLIENT_ID')
DISCORD_CLIENT_SECRET = os.getenv('DISCORD_CLIENT_SECRET')
DISCORD_GUILD_ID = os.getenv('DISCORD_GUILD_ID')
DISCORD_ADMIN_ROLE_ID = os.getenv('DISCORD_ADMIN_ROLE_ID')

# Flask Secret Key aus .env
FLASK_SECRET_KEY = os.getenv('FLASK_SECRET_KEY')
