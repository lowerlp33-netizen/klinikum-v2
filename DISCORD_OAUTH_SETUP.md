# 🔐 Discord OAuth2 Login Setup

## 🎯 Was wurde implementiert?

Das System hat jetzt **Discord OAuth2 Login** mit rollenbasierter Berechtigung:

- ✅ **Login-Pflicht** für `/rechnungen`
- ✅ **Normale Benutzer** sehen nur ihre eigenen Rechnungen
- ✅ **Admins** (Rolle `1340756375353032815`) sehen alle Rechnungen
- ✅ **Server-Mitgliedschaft** erforderlich (`1236072874314305566`)

## 🔧 Discord Application Setup

### 1. Discord Developer Portal
1. Gehe zu [Discord Developer Portal](https://discord.com/developers/applications)
2. Klicke **"New Application"**
3. Name: **"Klinikum Hamburg Website"**
4. Erstelle die Application

### 2. OAuth2 Konfiguration
1. Gehe zu **"OAuth2"** → **"General"**
2. **Client ID** kopieren
3. **Client Secret** generieren und kopieren
4. **Redirects** hinzufügen: `http://localhost:8080/auth/callback`

### 3. Bot Permissions (Optional)
Für erweiterte Rollen-Prüfung:
1. **"Bot"** Tab → **"Add Bot"**
2. **Token** kopieren (für Rollen-API-Calls)
3. **Scopes:** `bot`, `identify`, `guilds`
4. **Permissions:** `View Channels`, `Read Message History`

## 🔧 Code Konfiguration

### 1. Discord Config in `server.py` aktualisieren:
```python
DISCORD_CONFIG = {
    'CLIENT_ID': 'DEINE_CLIENT_ID_HIER',           # Aus Developer Portal
    'CLIENT_SECRET': 'DEIN_CLIENT_SECRET_HIER',    # Aus Developer Portal
    'REDIRECT_URI': 'http://localhost:8080/auth/callback',
    'SCOPE': 'identify guilds',
    'GUILD_ID': '1236072874314305566',             # Dein Server (bereits konfiguriert)
    'ADMIN_ROLE_ID': '1340756375353032815'         # Admin-Rolle (bereits konfiguriert)
}
```

### 2. Für echte Rollen-Prüfung (Bot-Token erforderlich):
```python
# In get_discord_guild_member() Funktion
def check_user_roles(bot_token, guild_id, user_id):
    """Prüft Benutzer-Rollen mit Bot-Token"""
    headers = {'Authorization': f'Bot {bot_token}'}
    response = requests.get(
        f'https://discord.com/api/guilds/{guild_id}/members/{user_id}',
        headers=headers
    )
    if response.status_code == 200:
        member_data = response.json()
        return member_data.get('roles', [])
    return []
```

## 🚀 Wie es funktioniert

### 1. Login-Flow:
```
1. Benutzer klickt "Mit Discord anmelden"
2. Weiterleitung zu Discord OAuth2
3. Benutzer autorisiert die App
4. Callback mit Authorization Code
5. Code wird gegen Access Token getauscht
6. Benutzerinformationen werden abgerufen
7. Server-Mitgliedschaft wird geprüft
8. Session wird erstellt
9. Weiterleitung zu /rechnungen
```

### 2. Berechtigung-Prüfung:
```python
# Normale Benutzer
if not user.is_admin:
    # Zeige nur eigene Rechnungen
    filtered_rechnungen = filter_user_rechnungen(user)

# Admins
if user.is_admin:
    # Zeige alle Rechnungen
    filtered_rechnungen = all_rechnungen
```

### 3. Rechnungs-Filterung:
```python
# Prüfe ob Rechnung dem Benutzer gehört
if (rechnung.empfaenger_discord == user.username or
    rechnung.empfaenger_ic.lower() in user.username.lower()):
    # Benutzer darf Rechnung sehen
```

## 🎮 Benutzer-Erfahrung

### **Normale Benutzer:**
- ✅ Sehen nur ihre eigenen Rechnungen
- ✅ Badge: "👤 Patient"
- ✅ Info-Box: "Sie sehen nur Ihre eigenen Rechnungen"

### **Administratoren:**
- ✅ Sehen alle Rechnungen
- ✅ Badge: "👑 Administrator"
- ✅ Vollzugriff auf alle Funktionen

### **Nicht-Mitglieder:**
- ❌ Fehlerseite: "Sie sind nicht Mitglied des Klinikum-Servers!"
- ❌ Kein Zugriff auf Rechnungen

## 🔒 Sicherheit

### ✅ Implementiert:
- **Session-basierte Authentifizierung**
- **Server-Mitgliedschaft-Prüfung**
- **Rechnungs-Filterung** nach Benutzer
- **403 Forbidden** für unbefugte Zugriffe
- **CSRF-Schutz** durch Discord OAuth2

### 🚧 TODO (Erweiterte Sicherheit):
- **Bot-Token** für echte Rollen-Prüfung
- **Rate Limiting** für Login-Versuche
- **Session Timeout** konfigurieren
- **HTTPS** in Produktion

## 📊 Neue Routes

| Route | Beschreibung | Login | Admin |
|-------|-------------|--------|-------|
| `/` | Startseite | ❌ | ❌ |
| `/login` | Discord Login | ❌ | ❌ |
| `/auth/callback` | OAuth2 Callback | ❌ | ❌ |
| `/logout` | Abmelden | ❌ | ❌ |
| `/rechnungen` | Rechnungsliste | ✅ | Gefiltert |
| `/rechnung/<id>` | Rechnung Details | ✅ | Gefiltert |
| `/rechnung/<id>/pdf` | PDF Download | ✅ | Gefiltert |

## 🎯 Testen

### 1. Normale Benutzer:
```
1. Mit Discord anmelden (ohne Admin-Rolle)
2. Sollte nur eigene Rechnungen sehen
3. Badge: "👤 Patient"
4. Fremde Rechnungen → 403 Forbidden
```

### 2. Administratoren:
```
1. Mit Discord anmelden (mit Admin-Rolle)
2. Sollte alle Rechnungen sehen
3. Badge: "👑 Administrator"
4. Vollzugriff auf alle Rechnungen
```

### 3. Nicht-Mitglieder:
```
1. Mit Discord anmelden (nicht im Server)
2. Fehlerseite: "Sie sind nicht Mitglied..."
3. Kein Zugriff auf geschützte Bereiche
```

Das System ist jetzt **richtig professionell** mit Discord-Integration und rollenbasierter Sicherheit! 🏥🔐✨
