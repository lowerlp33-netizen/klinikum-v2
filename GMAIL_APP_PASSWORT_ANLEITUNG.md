# 🔐 Gmail App-Passwort erstellen - Schritt für Schritt

## ❌ Problem: "Invalid credentials (Failure)"

Das bedeutet, dass das Passwort `Sinaj##2705` **NICHT** das richtige Gmail App-Passwort ist. Gmail benötigt spezielle App-Passwörter für externe Anwendungen.

## 🔧 Lösung: Gmail App-Passwort erstellen

### Schritt 1: 2-Faktor-Authentifizierung aktivieren
1. Gehe zu [myaccount.google.com](https://myaccount.google.com/)
2. Klicke auf **"Sicherheit"** (links im Menü)
3. Unter **"Bei Google anmelden"** → **"Bestätigung in zwei Schritten"**
4. Falls nicht aktiviert: **Aktiviere 2FA** (erforderlich für App-Passwörter!)

### Schritt 2: App-Passwort generieren
1. Gehe zurück zu **"Sicherheit"**
2. Unter **"Bei Google anmelden"** → **"App-Passwörter"**
3. Falls nicht sichtbar: Stelle sicher, dass 2FA aktiviert ist
4. Klicke auf **"App-Passwörter"**
5. Wähle **"App auswählen"** → **"Sonstige (Benutzerdefinierter Name)"**
6. Gib ein: **"Klinikum Discord Bot"**
7. Klicke **"Generieren"**

### Schritt 3: App-Passwort kopieren
- Du erhältst ein **16-stelliges Passwort** wie: `abcd efgh ijkl mnop`
- **WICHTIG:** Kopiere es SOFORT (wird nur einmal angezeigt!)
- Format: 4 Blöcke à 4 Zeichen, getrennt durch Leerzeichen

### Schritt 4: Passwort in Code einfügen
Bearbeite `email_monitor.py` Zeile 23:

```python
# Vorher:
'PASSWORD': 'HIER_APP_PASSWORT_EINFÜGEN',

# Nachher (Beispiel):
'PASSWORD': 'abcd efgh ijkl mnop',    # Dein echtes App-Passwort
```

## ✅ Testen

Nach dem Einfügen des App-Passworts:

```bash
python main.py
```

Dann im Discord:
```
!emailtest
```

Du solltest sehen:
```
✅ E-Mail Verbindung erfolgreich!
📊 Statistiken: Gesamt: X E-Mails, Ungelesen: Y E-Mails
```

## 🚨 Häufige Fehler

### ❌ "Invalid credentials"
- **Ursache:** Falsches oder kein App-Passwort
- **Lösung:** Neues App-Passwort generieren

### ❌ "App passwords not available"
- **Ursache:** 2FA nicht aktiviert
- **Lösung:** 2-Faktor-Authentifizierung aktivieren

### ❌ "Less secure app access"
- **Ursache:** Veraltete Methode (nicht mehr verfügbar)
- **Lösung:** Nur App-Passwörter funktionieren noch

## 🔒 Sicherheit

- ✅ **App-Passwort ≠ Gmail-Passwort** (separates, sicheres Passwort)
- ✅ **Nur für diese App** (kann jederzeit widerrufen werden)
- ✅ **Kein Zugriff** auf andere Google-Dienste
- ✅ **Verschlüsselte Verbindung** (SSL/TLS)

## 📧 Alternative: Andere E-Mail-Provider

Falls Gmail zu kompliziert ist, kannst du auch andere Provider verwenden:

### Outlook/Hotmail:
```python
EMAIL_CONFIG = {
    'IMAP_SERVER': 'outlook.office365.com',
    'IMAP_PORT': 993,
    'SMTP_SERVER': 'smtp-mail.outlook.com',
    'SMTP_PORT': 587,
    'EMAIL': 'deine-email@outlook.com',
    'PASSWORD': 'dein-outlook-passwort',  # Normales Passwort
}
```

### Yahoo Mail:
```python
EMAIL_CONFIG = {
    'IMAP_SERVER': 'imap.mail.yahoo.com',
    'IMAP_PORT': 993,
    'SMTP_SERVER': 'smtp.mail.yahoo.com',
    'SMTP_PORT': 587,
    'EMAIL': 'deine-email@yahoo.com',
    'PASSWORD': 'dein-yahoo-app-passwort',  # Yahoo App-Passwort
}
```

## 🎯 Zusammenfassung

1. **2FA aktivieren** in Gmail
2. **App-Passwort generieren** (16 Zeichen)
3. **Passwort einfügen** in `email_monitor.py`
4. **System testen** mit `!emailtest`

Nach diesen Schritten sollte das E-Mail-System perfekt funktionieren! 🎉
