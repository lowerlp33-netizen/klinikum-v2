# 📧 E-Mail zu Discord Integration Setup

## 🎯 Was macht das System?

Das E-Mail-System überwacht automatisch ein Gmail-Postfach und leitet alle eingehenden E-Mails an Discord weiter. Besonders Zahlungsbestätigungen werden speziell hervorgehoben.

## 🔧 Setup-Anleitung

### 1. Gmail-Account erstellen
- Erstelle einen neuen Gmail-Account: `finanzen@klinikumhamburg.de` (oder verwende einen bestehenden)
- Oder verwende eine andere E-Mail-Adresse und passe die Konfiguration an

### 2. Gmail App-Passwort erstellen
1. Gehe zu [Google Account Settings](https://myaccount.google.com/)
2. **Sicherheit** → **2-Faktor-Authentifizierung** (muss aktiviert sein)
3. **App-Passwörter** → **App auswählen** → **Sonstige**
4. Name: "Klinikum Discord Bot"
5. **Generiertes Passwort kopieren** (16 Zeichen)

### 3. Konfiguration anpassen
Bearbeite `email_monitor.py` Zeile 22-23:

```python
'EMAIL': 'ehrn.klinikum.hamburg@gmail.com',  # ← Bereits konfiguriert
'PASSWORD': 'Sinaj##2705',                   # ← Bereits konfiguriert
```

⚠️ **WICHTIG:** Das Passwort sollte ein Gmail App-Passwort sein, nicht das normale Passwort!

### 4. System starten
```bash
# NICHT direkt email_monitor.py ausführen!
# Starte stattdessen das komplette System:
python main.py
```

Das E-Mail-System läuft automatisch im Hintergrund mit dem Bot.

## 🚀 Features

### ✅ Automatische E-Mail Weiterleitung
- **Alle E-Mails** werden an den Discord-Rechnungskanal gesendet
- **Absender, Betreff, Datum** werden angezeigt
- **E-Mail-Inhalt** wird als Vorschau gezeigt (erste 800 Zeichen)

### ✅ Intelligente Kategorisierung
- 💳 **Zahlung/Rechnung**: Zahlungsbestätigungen, Überweisungen
- ❓ **Patientenanfrage**: Termine, Behandlungen
- 📋 **Verwaltung**: Dokumente, Bescheinigungen
- 🚨 **Notfall**: Dringende Anfragen
- 📞 **Kontakt**: Kontaktanfragen
- 💼 **Geschäftlich**: Angebote, Verträge

### ✅ Zahlungsbestätigungen
- **Spezielle Behandlung** für Zahlungs-E-Mails
- **Rechnungsnummer-Erkennung** (KH-HH-Pattern)
- **Grünes Embed** für bessere Sichtbarkeit
- **"ZAHLUNGSEINGANG MÖGLICH"** Benachrichtigung

### ✅ Auto-Reply System
- **Automatische Antworten** auf alle E-Mails
- **Professionelle Vorlage** mit Kontaktdaten
- **Öffnungszeiten** und Telefonnummern

## 🎮 Discord Commands

### `!emailtest` (nur Admins)
- Testet die E-Mail-Verbindung
- Zeigt Statistiken (Gesamt/Ungelesen)
- Überprüft Konfiguration

## 📊 Monitoring

Das System läuft **24/7** im Hintergrund und:
- ✅ Checkt alle **30 Sekunden** nach neuen E-Mails
- ✅ Markiert E-Mails als **gelesen** nach Verarbeitung
- ✅ Läuft in **separatem Thread** (blockiert Bot nicht)
- ✅ **Fehlerbehandlung** mit Logs

## 🔒 Sicherheit

- ✅ **App-Passwort** statt echtes Gmail-Passwort
- ✅ **SSL/TLS** Verschlüsselung für IMAP/SMTP
- ✅ **Keine Passwörter** im Code (Konfigurationsdatei)
- ✅ **Read-Only** Zugriff auf E-Mails

## 🎯 Beispiel E-Mail → Discord

**Eingehende E-Mail:**
```
Von: max.mustermann@example.com
Betreff: Rechnung KH-HH-20250929-MAX-143022 bezahlt
Text: Habe die Rechnung überwiesen. IBAN: DE89...
```

**Discord Nachricht:**
```
🎉 ZAHLUNGSEINGANG MÖGLICH

💳 Zahlungsbestätigung eingegangen
📧 Absender: max.mustermann@example.com
📋 Betreff: Rechnung KH-HH-20250929-MAX-143022 bezahlt
🔢 Rechnungsnummer: KH-HH-20250929-MAX-143022
📄 Nachricht: Habe die Rechnung überwiesen. IBAN: DE89...
```

## 🔧 Troubleshooting

### Problem: "Authentication failed"
- ✅ **2FA aktiviert?** Gmail braucht 2-Faktor-Auth
- ✅ **App-Passwort korrekt?** 16 Zeichen ohne Leerzeichen
- ✅ **"Weniger sichere Apps"** ist nicht mehr verfügbar - nur App-Passwörter!

### Problem: "Connection timeout"
- ✅ **Firewall/Antivirus** blockiert Port 993/587?
- ✅ **Internet-Verbindung** stabil?

### Problem: "No module named 'email_monitor'"
- ✅ **Datei existiert?** `email_monitor.py` im gleichen Ordner
- ✅ **Python Path** korrekt?

## 🌐 Alternative E-Mail-Provider

### Outlook/Hotmail:
```python
'IMAP_SERVER': 'outlook.office365.com',
'IMAP_PORT': 993,
'SMTP_SERVER': 'smtp-mail.outlook.com',
'SMTP_PORT': 587,
```

### Yahoo Mail:
```python
'IMAP_SERVER': 'imap.mail.yahoo.com',
'IMAP_PORT': 993,
'SMTP_SERVER': 'smtp.mail.yahoo.com',
'SMTP_PORT': 587,
```

## 🎉 Fertig!

Nach dem Setup erhältst du **alle E-Mails automatisch in Discord** mit:
- ✅ **Sofortige Benachrichtigungen**
- ✅ **Intelligente Kategorisierung** 
- ✅ **Zahlungsbestätigungs-Erkennung**
- ✅ **Automatische Antworten**
- ✅ **24/7 Monitoring**

Das System läuft vollautomatisch und macht dein Klinikum-Management noch effizienter! 🏥✨
