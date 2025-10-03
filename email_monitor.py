import imaplib
import email
import discord
import asyncio
import time
import re
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.image import MIMEImage
from email.mime.base import MIMEBase
from email import encoders
import smtplib
from datetime import datetime
import threading
import json
import os
import uuid

# Discord Bot Setup
from config import BOT_TOKEN, RECHNUNG_CHANNEL_ID, KLINIKUM_COLOR, EMAIL_ADDRESS, EMAIL_PASSWORD

# E-Mail Konfiguration
EMAIL_CONFIG = {
    'IMAP_SERVER': 'imap.gmail.com',
    'IMAP_PORT': 993,
    'SMTP_SERVER': 'smtp.gmail.com', 
    'SMTP_PORT': 587,
    'EMAIL': EMAIL_ADDRESS,     # Aus .env Datei
    'PASSWORD': EMAIL_PASSWORD, # Aus .env Datei
    'CHECK_INTERVAL': 30,  # Sekunden zwischen Checks
    'CONTACT_FORM_EMAIL': 'ehrn.klinikum.hamburg@gmail.com',  # Zieladresse für Kontaktformular
    
    # E-Mail-Adresse zu Discord-Channel Mapping
    'EMAIL_CHANNELS': {
        'ehrn.klinikum.hamburg@gmail.com': RECHNUNG_CHANNEL_ID,  # Standard-Kanal
        'finanzen@klinikumhamburg.de': 1381237564043821076,   # Rechnungen
        'kontakt@klinikumhamburg.de': 1381296296450719834,      # Kontakt
        'info@klinikumhamburg.de': 1381296296450719834,         # Allgemeine Infos
        # Weitere E-Mail-Adressen können hier hinzugefügt werden
    }
}

def get_channel_for_email(email_address):
    """Ermittelt den Discord-Channel für eine E-Mail-Adresse"""
    # Normalisiere E-Mail-Adresse (lowercase)
    email_address = email_address.lower().strip()
    
    # Suche in EMAIL_CHANNELS Mapping
    channel_id = EMAIL_CONFIG['EMAIL_CHANNELS'].get(email_address)
    
    if channel_id:
        return channel_id
    
    # Fallback: Standard-Kanal
    print(f"⚠️ E-Mail-Adresse '{email_address}' nicht in Channel-Mapping gefunden, verwende Standard-Kanal")
    return RECHNUNG_CHANNEL_ID

# Persistente E-Mail Reply View
class EmailReplyView(discord.ui.View):
    def __init__(self, email_data):
        super().__init__(timeout=None)
        self.email_data = email_data
        # Setze Custom-ID für den Button
        self.reply_button.custom_id = f'email_reply_{email_data["id"]}'
    
    @discord.ui.button(label='Reply', emoji='↩️', style=discord.ButtonStyle.primary)
    async def reply_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Prüfe ob bereits geantwortet wurde
        if self._is_already_replied():
            await interaction.response.send_message(
                "❌ Auf diese E-Mail wurde bereits geantwortet!", 
                ephemeral=True
            )
            return
        
        # Öffne Reply-Modal
        modal = EmailReplyModal(self.email_data, self)
        await interaction.response.send_modal(modal)
    
    def _is_already_replied(self):
        """Prüft ob bereits auf diese E-Mail geantwortet wurde"""
        try:
            replies_file = 'data/email_replies.json'
            if os.path.exists(replies_file):
                with open(replies_file, 'r', encoding='utf-8') as f:
                    replies = json.load(f)
                return self.email_data['id'] in replies
        except Exception as e:
            print(f"Fehler beim Prüfen der Antworten: {e}")
        return False
    
    def disable_reply_button(self):
        """Deaktiviert den Reply-Button"""
        self.reply_button.disabled = True
        self.reply_button.label = 'Beantwortet'
        self.reply_button.emoji = '✅'
        self.reply_button.style = discord.ButtonStyle.success

# E-Mail Reply Modal
class EmailReplyModal(discord.ui.Modal):
    def __init__(self, email_data, view):
        super().__init__(title=f"Antwort auf: {email_data['subject'][:50]}...")
        self.email_data = email_data
        self.view = view
        
        # Betreff-Feld (vorausgefüllt)
        self.subject = discord.ui.TextInput(
            label='Betreff',
            default=f"Re: {email_data['subject']}",
            max_length=200
        )
        self.add_item(self.subject)
        
        # Nachricht-Feld
        self.message = discord.ui.TextInput(
            label='Nachricht',
            style=discord.TextStyle.paragraph,
            placeholder='Ihre Antwort...',
            max_length=2000
        )
        self.add_item(self.message)
    
    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer()
        
        try:
            # Sende E-Mail Reply
            success = await self._send_email_reply(
                self.email_data['sender'],
                self.subject.value,
                self.message.value,
                interaction.user
            )
            
            if success:
                # Speichere E-Mail online
                online_url = self._save_email_online(
                    self.email_data['sender'],  # Empfänger ist der ursprüngliche Absender
                    self.subject.value, 
                    self.message.value, 
                    interaction.user.display_name,
                    datetime.now().strftime('%d.%m.%Y %H:%M')
                )
                
                # Markiere als beantwortet
                self._mark_as_replied()
                
                # Deaktiviere Button
                self.view.disable_reply_button()
                
                # Erstelle Thread mit Antwort-Infos (verwende followup statt original message)
                await self._create_reply_thread_followup(interaction)
                
                # Versuche Button zu deaktivieren (optional, da Thread wichtiger ist)
                try:
                    # Hole die ursprüngliche Nachricht und update sie
                    original_message = None
                    async for message in interaction.channel.history(limit=50):
                        if message.embeds and any('E-Mail empfangen' in embed.title for embed in message.embeds):
                            if message.components and any(component.children for component in message.components if hasattr(component, 'children')):
                                original_message = message
                                break
                    
                    if original_message:
                        # Deaktiviere den Button in der gefundenen Nachricht
                        self.view.disable_reply_button()
                        await original_message.edit(view=self.view)
                        print("✅ Reply-Button erfolgreich deaktiviert")
                except Exception as e:
                    print(f"⚠️ Button konnte nicht deaktiviert werden: {e} (E-Mail wurde trotzdem gesendet)")
                
                await interaction.followup.send(
                    "✅ E-Mail-Antwort erfolgreich gesendet!", 
                    ephemeral=True
                )
            else:
                await interaction.followup.send(
                    "❌ Fehler beim Senden der E-Mail-Antwort!", 
                    ephemeral=True
                )
                
        except Exception as e:
            print(f"Fehler beim Senden der E-Mail-Antwort: {e}")
            await interaction.followup.send(
                "❌ Fehler beim Senden der E-Mail-Antwort!", 
                ephemeral=True
            )
    
    async def _send_email_reply(self, to_email, subject, message_body, user):
        """Sendet die professionelle E-Mail-Antwort mit HTML-Design"""
        try:
            # SMTP-Verbindung
            server = smtplib.SMTP(EMAIL_CONFIG['SMTP_SERVER'], EMAIL_CONFIG['SMTP_PORT'])
            server.starttls()
            server.login(EMAIL_CONFIG['EMAIL'], EMAIL_CONFIG['PASSWORD'])
            
            # E-Mail erstellen
            msg = MIMEMultipart('related')
            msg['From'] = f"Klinikum Hamburg <{EMAIL_CONFIG['EMAIL']}>"
            msg['To'] = to_email
            msg['Subject'] = subject
            
            # Generiere Online-URL für diese E-Mail
            email_id = str(uuid.uuid4())
            online_url = f"http://localhost:8080/email/{email_id}"
            
            # HTML-Inhalt erstellen
            html_content = self._create_professional_html_email(
                message_body, 
                user.display_name,
                datetime.now().strftime('%d.%m.%Y %H:%M'),
                online_url
            )
            
            # Speichere E-Mail für Online-Ansicht
            self._save_email_for_online_view(
                email_id,
                to_email,  # to_email ist der Parameter der Funktion
                subject,   # subject ist der Parameter der Funktion
                message_body,
                user.display_name,
                datetime.now().strftime('%d.%m.%Y %H:%M')
            )
            
            # HTML-Teil hinzufügen
            msg_alternative = MIMEMultipart('alternative')
            msg.attach(msg_alternative)
            
            # Plain-Text Fallback
            plain_text = f"{message_body}\n\n---\nMit freundlichen Grüßen\nKlinikum Hamburg\nBeantwortet von: {user.display_name}\n{datetime.now().strftime('%d.%m.%Y %H:%M')}"
            msg_alternative.attach(MIMEText(plain_text, 'plain', 'utf-8'))
            
            # HTML-Version
            msg_alternative.attach(MIMEText(html_content, 'html', 'utf-8'))
            
            # Klinikum Hamburg Logo als Anhang hinzufügen
            logo_path = 'KlinikumHamburg.png'
            if os.path.exists(logo_path):
                try:
                    with open(logo_path, 'rb') as f:
                        logo_data = f.read()
                    
                    logo_attachment = MIMEImage(logo_data)
                    logo_attachment.add_header('Content-ID', '<klinikum_logo>')
                    logo_attachment.add_header('Content-Disposition', 'inline', filename='KlinikumHamburg.png')
                    msg.attach(logo_attachment)
                    print(f"✅ {logo_path} Logo erfolgreich angehängt")
                except Exception as e:
                    print(f"⚠️ {logo_path} Logo konnte nicht angehängt werden: {e}")
            else:
                print(f"⚠️ {logo_path} nicht gefunden im Hauptverzeichnis")
            
            # E-Mail senden
            server.send_message(msg)
            server.quit()
            
            print(f"✅ Professionelle E-Mail-Antwort gesendet an {to_email}")
            return True
            
        except Exception as e:
            print(f"❌ Fehler beim Senden der E-Mail: {e}")
            return False
    
    def _create_professional_html_email(self, message_body, sender_name, timestamp, online_url=None):
        """Erstellt professionelle HTML-E-Mail im Klinikum-Design"""
        online_link = f'<div style="text-align: center; margin: 30px 0; padding: 25px; background: var(--klinikum-white); border: 2px solid var(--klinikum-primary); border-radius: 12px; box-shadow: 0 4px 12px rgba(254, 202, 27, 0.25);"><a href="{online_url}" style="background: linear-gradient(135deg, #FECA1B 0%, #FFCA19 100%); color: var(--klinikum-black); padding: 15px 30px; text-decoration: none; border-radius: 8px; font-weight: 700; display: inline-block; box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15); transition: all 0.3s ease; border: 2px solid var(--klinikum-black);">📧 Online ansehen</a><br><small style="color: var(--klinikum-black); margin-top: 15px; display: block; font-weight: 600;">Diese E-Mail ist auch online verfügbar</small></div>' if online_url else ''
        
        html_template = f"""
<!DOCTYPE html>
<html lang="de">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Klinikum Hamburg - Antwort</title>
    <style>
        :root {{
            --klinikum-primary: #FECA1B;
            --klinikum-secondary: #FFCA19;
            --klinikum-accent: #FECB20;
            --klinikum-dark: #595959;
            --klinikum-light: #FEFEFE;
            --klinikum-white: #ffffff;
            --klinikum-black: #000000;
        }}
        
        body {{
            font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
            line-height: 1.6;
            color: var(--klinikum-dark);
            max-width: 700px;
            margin: 0 auto;
            background: linear-gradient(135deg, #FEFEFE 0%, #f5f5f5 100%);
            padding: 20px;
        }}
        
        .email-container {{
            background-color: var(--klinikum-white);
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(254, 202, 27, 0.35);
            overflow: hidden;
            border: 2px solid var(--klinikum-primary);
        }}
        
        .header {{
            background: linear-gradient(135deg, #FECA1B 0%, #FFCA19 100%);
            color: var(--klinikum-black);
            padding: 40px;
            text-align: center;
        }}
        
        .logo {{
            max-width: 120px;
            height: auto;
            margin-bottom: 20px;
            background: var(--klinikum-white);
            padding: 10px;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
        }}
        
        .header h1 {{
            margin: 0;
            font-size: 32px;
            font-weight: 700;
            color: var(--klinikum-black);
            text-shadow: none;
        }}
        
        .header p {{
            margin: 10px 0 0 0;
            font-size: 16px;
            color: var(--klinikum-dark);
            font-weight: 500;
        }}
        
        .content {{
            padding: 40px;
            background: var(--klinikum-white);
        }}
        
        .greeting {{
            font-size: 18px;
            color: var(--klinikum-dark);
            margin-bottom: 25px;
            font-weight: 500;
        }}
        
        .message-box {{
            background: linear-gradient(135deg, #FEFEFE 0%, #f5f5f5 100%);
            border: 2px solid var(--klinikum-primary);
            border-left: 6px solid var(--klinikum-primary);
            padding: 25px;
            margin: 25px 0;
            border-radius: 8px;
            box-shadow: 0 4px 12px rgba(254, 202, 27, 0.25);
            font-size: 16px;
            line-height: 1.7;
            color: var(--klinikum-dark);
        }}
        
        .signature {{
            margin-top: 35px;
            padding-top: 25px;
            border-top: 3px solid var(--klinikum-primary);
        }}
        
        .signature-card {{
            background: linear-gradient(135deg, #FECA1B 0%, #FFCA19 100%);
            color: var(--klinikum-black);
            padding: 25px;
            border-radius: 8px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            box-shadow: 0 4px 12px rgba(254, 202, 27, 0.25);
        }}
        
        .signature-info h3 {{
            margin: 0 0 8px 0;
            font-size: 18px;
            font-weight: 700;
            color: var(--klinikum-black);
        }}
        
        .signature-info p {{
            margin: 0;
            font-size: 14px;
            color: var(--klinikum-dark);
            font-weight: 500;
        }}
        
        .signature-timestamp {{
            text-align: right;
            font-size: 14px;
            color: var(--klinikum-dark);
            font-weight: 500;
        }}
        
        .footer {{
            background: linear-gradient(135deg, #595959 0%, #404040 100%);
            color: var(--klinikum-white);
            padding: 35px;
            text-align: center;
        }}
        
        .footer-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 25px;
            margin-bottom: 25px;
        }}
        
        .footer-section h4 {{
            margin-bottom: 12px;
            font-size: 16px;
            font-weight: 700;
            color: var(--klinikum-primary);
        }}
        
        .footer-section p, .footer-section a {{
            margin: 6px 0;
            color: var(--klinikum-white);
            text-decoration: none;
            font-size: 14px;
            font-weight: 500;
        }}
        
        .footer-section a:hover {{
            color: var(--klinikum-primary);
            text-decoration: underline;
        }}
        
        .footer-divider {{
            height: 2px;
            background: var(--klinikum-primary);
            margin: 25px 0 20px 0;
        }}
        
        .footer-bottom {{
            font-size: 12px;
            color: var(--klinikum-white);
            line-height: 1.5;
            font-weight: 500;
        }}
        
        .divider {{
            height: 3px;
            background: linear-gradient(90deg, #FECA1B, #FFCA19, #FECA1B);
            margin: 0;
            border: none;
        }}
        
        @media (max-width: 600px) {{
            body {{
                padding: 10px;
            }}
            .header, .content, .footer {{
                padding: 25px 20px;
            }}
            .signature-card {{
                flex-direction: column;
                text-align: center;
                gap: 15px;
            }}
            .footer-grid {{
                grid-template-columns: 1fr;
                gap: 20px;
            }}
        }}
    </style>
</head>
<body>
    <div class="email-container">
        <div class="header">
            <img src="cid:klinikum_logo" alt="Klinikum Hamburg Logo" class="logo">
            <h1>Klinikum Hamburg</h1>
            <p>Städtisches Krankenhaus • Exzellente Medizin</p>
        </div>
        
        <hr class="divider">
        
        <div class="content">
            <h2 style="color: var(--klinikum-dark); margin-top: 0; font-size: 24px; font-weight: 700;">Ihre Anfrage</h2>
            
            <p class="greeting">Sehr geehrte Damen und Herren,</p>
            
            <p>vielen Dank für Ihre Nachricht. Gerne antworten wir Ihnen wie folgt:</p>
            
            <div class="message-box">
                {self._format_message_for_html(message_body)}
            </div>
            
            <p>Bei weiteren Fragen stehen wir Ihnen gerne zur Verfügung.</p>
            
            <div class="signature">
                <div class="signature-card">
                    <div class="signature-info">
                        <h3>Mit freundlichen Grüßen</h3>
                        <p><strong>{sender_name}</strong></p>
                        <p>Klinikum Hamburg</p>
                    </div>
                    <div class="signature-timestamp">
                        <strong>Gesendet am:</strong><br>
                        {timestamp}
                    </div>
                </div>
            </div>
        </div>
        
        {online_link}
        
        <div class="footer">
            <div class="footer-grid">
                <div class="footer-section">
                    <h4>🏥 Klinikum Hamburg</h4>
                    <p>Groß-Sand 1</p>
                    <p>20095 Hamburg</p>
                </div>
                <div class="footer-section">
                    <h4>📍 Standort</h4>
                    <p>Postleitzahl: 20095</p>
                    <p>Stadtteil: Hamburg-Altstadt</p>
                    <a href="mailto:{EMAIL_CONFIG['EMAIL']}">{EMAIL_CONFIG['EMAIL']}</a>
                </div>
                <div class="footer-section">
                    <h4>🚨 Notaufnahme</h4>
                    <p>24 Stunden geöffnet</p>
                    <p>Notfall: 112</p>
                </div>
            </div>
            
            <div class="footer-divider"></div>
            
            <div class="footer-bottom">
                <p>Diese E-Mail wurde automatisch vom Klinikum Hamburg E-Mail-System generiert.</p>
                {f'<p>Online verfügbar unter: <a href="{online_url}" style="color: var(--klinikum-primary);">{online_url}</a></p>' if online_url else ''}
            </div>
        </div>
    </div>
</body>
</html>
        """
        
        return html_template
    
    def _format_message_for_html(self, message):
        """Formatiert die Nachricht für HTML (Zeilenumbrüche, etc.)"""
        # Ersetze Zeilenumbrüche mit HTML-Zeilenumbrüchen
        formatted = message.replace('\n', '<br>')
        
        # Escape HTML-Zeichen für Sicherheit
        import html
        formatted = html.escape(formatted)
        
        # Setze <br> Tags wieder ein
        formatted = formatted.replace('&lt;br&gt;', '<br>')
        
        return formatted
    
    def _mark_as_replied(self):
        """Markiert die E-Mail als beantwortet"""
        try:
            os.makedirs('data', exist_ok=True)
            replies_file = 'data/email_replies.json'
            
            replies = {}
            if os.path.exists(replies_file):
                with open(replies_file, 'r', encoding='utf-8') as f:
                    replies = json.load(f)
            
            replies[self.email_data['id']] = {
                'replied_at': datetime.now().isoformat(),
                'subject': self.subject.value,
                'message': self.message.value
            }
            
            with open(replies_file, 'w', encoding='utf-8') as f:
                json.dump(replies, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"Fehler beim Markieren als beantwortet: {e}")
    
    async def _create_reply_thread(self, interaction):
        """Erstellt einen Thread mit Antwort-Informationen"""
        try:
            # Hole die ursprüngliche Nachricht
            original_message = interaction.message
            
            # Erstelle Thread
            thread = await original_message.create_thread(
                name=f"Antwort: {self.email_data['subject'][:50]}..."
            )
            
            # Antwort-Info Embed
            reply_embed = discord.Embed(
                title="📤 E-Mail Antwort gesendet",
                description="Details zur gesendeten Antwort:",
                color=0x00ff00
            )
            
            reply_embed.add_field(
                name="📧 An",
                value=self.email_data['sender'],
                inline=True
            )
            
            reply_embed.add_field(
                name="👤 Beantwortet von",
                value=interaction.user.display_name,
                inline=True
            )
            
            reply_embed.add_field(
                name="📅 Zeitpunkt",
                value=datetime.now().strftime('%d.%m.%Y %H:%M'),
                inline=True
            )
            
            reply_embed.add_field(
                name="📋 Betreff",
                value=self.subject.value,
                inline=False
            )
            
            reply_embed.add_field(
                name="📄 Nachricht",
                value=f"```{self.message.value[:1000]}```",
                inline=False
            )
            
            reply_embed.set_footer(
                text=f"©️ Klinikum Hamburg E-Mail System | Antwort-Thread"
            )
            
            await thread.send(embed=reply_embed)
            
        except Exception as e:
            print(f"Fehler beim Erstellen des Antwort-Threads: {e}")
    
    async def _create_reply_thread_followup(self, interaction):
        """Erstellt einen Thread mit Antwort-Informationen (Followup-Version)"""
        try:
            # Finde die ursprüngliche E-Mail-Nachricht im Channel
            original_message = None
            async for message in interaction.channel.history(limit=50):
                if (message.embeds and 
                    any('📧 Neue E-Mail empfangen' in embed.title for embed in message.embeds) and
                    any(embed.fields and any('Absender' in field.name and self.email_data['sender'] in field.value for field in embed.fields) for embed in message.embeds)):
                    original_message = message
                    break
            
            if not original_message:
                print("⚠️ Ursprüngliche E-Mail-Nachricht nicht gefunden für Thread-Erstellung")
                return
            
            # Erstelle Thread
            thread = await original_message.create_thread(
                name=f"Antwort: {self.email_data['subject'][:50]}..."
            )
            
            # Antwort-Info Embed
            reply_embed = discord.Embed(
                title="📤 E-Mail Antwort gesendet",
                description="Details zur gesendeten Antwort:",
                color=0x00ff00
            )
            
            reply_embed.add_field(
                name="📧 An",
                value=self.email_data['sender'],
                inline=True
            )
            
            reply_embed.add_field(
                name="👤 Beantwortet von",
                value=interaction.user.display_name,
                inline=True
            )
            
            reply_embed.add_field(
                name="📅 Zeitpunkt",
                value=datetime.now().strftime('%d.%m.%Y %H:%M'),
                inline=True
            )
            
            reply_embed.add_field(
                name="📋 Betreff",
                value=self.subject.value,
                inline=False
            )
            
            reply_embed.add_field(
                name="📄 Nachricht",
                value=f"```{self.message.value[:1000]}```",
                inline=False
            )
            
            reply_embed.set_footer(
                text=f"©️ Klinikum Hamburg E-Mail System | Antwort-Thread"
            )
            
            await thread.send(embed=reply_embed)
            print(f"✅ Antwort-Thread erfolgreich erstellt: {thread.name}")
            
        except Exception as e:
            print(f"Fehler beim Erstellen des Antwort-Threads: {e}")
    
    def _save_email_online(self, to_email, subject, message, sender_name, timestamp):
        """Speichert E-Mail für Online-Ansicht"""
        try:
            email_id = str(uuid.uuid4())
            
            # E-Mail-Daten für Online-Ansicht
            email_data = {
                'id': email_id,
                'to_email': to_email,
                'subject': subject,
                'message': message.replace('\n', '<br>'),  # HTML-Formatierung
                'sender_name': sender_name,
                'timestamp': timestamp,
                'created_at': datetime.now().isoformat()
            }
            
            # Speichere in sent_emails.json
            os.makedirs('data', exist_ok=True)
            emails_file = 'data/sent_emails.json'
            
            emails = {}
            if os.path.exists(emails_file):
                with open(emails_file, 'r', encoding='utf-8') as f:
                    emails = json.load(f)
            
            emails[email_id] = email_data
            
            with open(emails_file, 'w', encoding='utf-8') as f:
                json.dump(emails, f, ensure_ascii=False, indent=2)
            
            # Rückgabe der Online-URL
            online_url = f"http://localhost:8080/email/{email_id}"
            print(f"✅ E-Mail online gespeichert: {online_url}")
            return online_url
            
        except Exception as e:
            print(f"Fehler beim Online-Speichern der E-Mail: {e}")
            return None
    
    def _save_email_for_online_view(self, email_id, to_email, subject, message, sender_name, timestamp):
        """Speichert E-Mail-Daten für Online-Ansicht (interne Methode)"""
        try:
            # E-Mail-Daten für Online-Ansicht
            email_data = {
                'id': email_id,
                'to_email': to_email,
                'subject': subject,
                'message': message.replace('\n', '<br>'),  # HTML-Formatierung
                'sender_name': sender_name,
                'timestamp': timestamp,
                'created_at': datetime.now().isoformat()
            }
            
            # Speichere in sent_emails.json
            os.makedirs('data', exist_ok=True)
            emails_file = 'data/sent_emails.json'
            
            emails = {}
            if os.path.exists(emails_file):
                with open(emails_file, 'r', encoding='utf-8') as f:
                    emails = json.load(f)
            
            emails[email_id] = email_data
            
            with open(emails_file, 'w', encoding='utf-8') as f:
                json.dump(emails, f, ensure_ascii=False, indent=2)
            
            print(f"✅ E-Mail für Online-Ansicht gespeichert: {email_id}")
            
        except Exception as e:
            print(f"Fehler beim Speichern für Online-Ansicht: {e}")

class EmailMonitor:
    def __init__(self, bot):
        self.bot = bot
        self.running = False
        self.last_uid = None
        
    async def start_monitoring(self):
        """Startet das E-Mail Monitoring"""
        self.running = True
        print("📧 E-Mail Monitor gestartet...")
        
        # Starte Monitoring in separatem Thread
        monitor_thread = threading.Thread(target=self._monitor_emails, daemon=True)
        monitor_thread.start()
        
    def _monitor_emails(self):
        """Überwacht E-Mails in separatem Thread"""
        while self.running:
            try:
                # Verbinde zu Gmail IMAP
                mail = imaplib.IMAP4_SSL(EMAIL_CONFIG['IMAP_SERVER'], EMAIL_CONFIG['IMAP_PORT'])
                mail.login(EMAIL_CONFIG['EMAIL'], EMAIL_CONFIG['PASSWORD'])
                mail.select('INBOX')
                
                # Suche nach ungelesenen E-Mails
                status, messages = mail.search(None, 'UNSEEN')
                
                if status == 'OK' and messages[0]:
                    email_ids = messages[0].split()
                    
                    for email_id in email_ids:
                        # Hole E-Mail Details
                        status, msg_data = mail.fetch(email_id, '(RFC822)')
                        
                        if status == 'OK':
                            email_body = msg_data[0][1]
                            email_message = email.message_from_bytes(email_body)
                            
                            # Verarbeite E-Mail
                            asyncio.run_coroutine_threadsafe(
                                self._process_email(email_message),
                                self.bot.loop
                            )
                            
                            # Markiere als gelesen
                            mail.store(email_id, '+FLAGS', '\\Seen')
                
                mail.close()
                mail.logout()
                
            except Exception as e:
                print(f"❌ E-Mail Monitor Fehler: {e}")
            
            # Warte bis zum nächsten Check
            time.sleep(EMAIL_CONFIG['CHECK_INTERVAL'])
    
    async def _process_email(self, email_message):
        """Verarbeitet eine eingehende E-Mail"""
        try:
            # E-Mail Details extrahieren
            sender = email_message.get('From', 'Unbekannt')
            subject = email_message.get('Subject', 'Kein Betreff')
            date = email_message.get('Date', 'Unbekannt')
            
            # Empfänger-Informationen extrahieren
            recipients = self._extract_recipients(email_message)
            
            # E-Mail Inhalt extrahieren
            body = self._extract_email_body(email_message)
            
            # Prüfe ob es eine Zahlungsbestätigung ist
            if self._is_payment_confirmation(subject, body):
                await self._handle_payment_confirmation(sender, subject, body, recipients)
            else:
                await self._handle_general_email(sender, subject, body, date, recipients)
                
        except Exception as e:
            print(f"❌ Fehler beim Verarbeiten der E-Mail: {e}")
    
    def _extract_email_body(self, email_message):
        """Extrahiert den E-Mail Text"""
        body = ""
        
        if email_message.is_multipart():
            for part in email_message.walk():
                if part.get_content_type() == "text/plain":
                    body = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    break
        else:
            body = email_message.get_payload(decode=True).decode('utf-8', errors='ignore')
        
        return body[:1000]  # Limitiere auf 1000 Zeichen
    
    def _extract_recipients(self, email_message):
        """Extrahiert alle Empfänger-Informationen aus der E-Mail"""
        recipients = {
            'to': [],
            'cc': [],
            'bcc': [],
            'delivered_to': None
        }
        
        # Haupt-Empfänger (To)
        to_header = email_message.get('To', '')
        if to_header:
            recipients['to'] = [addr.strip() for addr in to_header.split(',') if addr.strip()]
        
        # CC-Empfänger
        cc_header = email_message.get('Cc', '')
        if cc_header:
            recipients['cc'] = [addr.strip() for addr in cc_header.split(',') if addr.strip()]
        
        # BCC-Empfänger (meist nicht sichtbar, aber manchmal in Delivered-To)
        bcc_header = email_message.get('Bcc', '')
        if bcc_header:
            recipients['bcc'] = [addr.strip() for addr in bcc_header.split(',') if addr.strip()]
        
        # Delivered-To Header (zeigt tatsächlichen Empfänger)
        delivered_to = email_message.get('Delivered-To', '')
        if delivered_to:
            recipients['delivered_to'] = delivered_to.strip()
        
        # X-Original-To Header (alternative)
        original_to = email_message.get('X-Original-To', '')
        if original_to and not recipients['delivered_to']:
            recipients['delivered_to'] = original_to.strip()
        
        return recipients
    
    def _format_recipients_display(self, recipients):
        """Formatiert Empfänger für Discord-Anzeige"""
        display_parts = []
        
        if recipients['to']:
            to_list = ', '.join(recipients['to'][:3])  # Max 3 anzeigen
            if len(recipients['to']) > 3:
                to_list += f" (+{len(recipients['to']) - 3} weitere)"
            display_parts.append(f"**An:** {to_list}")
        
        if recipients['cc']:
            cc_list = ', '.join(recipients['cc'][:2])  # Max 2 anzeigen
            if len(recipients['cc']) > 2:
                cc_list += f" (+{len(recipients['cc']) - 2} weitere)"
            display_parts.append(f"**CC:** {cc_list}")
        
        if recipients['delivered_to'] and recipients['delivered_to'] not in str(recipients['to']):
            display_parts.append(f"**Zugestellt an:** {recipients['delivered_to']}")
        
        return '\n'.join(display_parts) if display_parts else 'Empfänger unbekannt'
    
    def _categorize_by_recipient(self, recipients):
        """Kategorisiert E-Mails basierend auf Empfänger-Adresse"""
        # Alle Empfänger-Adressen sammeln
        all_recipients = []
        all_recipients.extend(recipients.get('to', []))
        all_recipients.extend(recipients.get('cc', []))
        if recipients.get('delivered_to'):
            all_recipients.append(recipients['delivered_to'])
        
        # Kategorien basierend auf E-Mail-Adressen
        email_categories = {
            'finanzen@klinikumhamburg.de': {
                'category': '💰 Finanzen',
                'mention': '<@&1381226848457068694>',
                'description': 'Rechnungen, Zahlungen und Finanzverwaltung'
            },
            'info@klinikumhamburg.de': {
                'category': '📋 Allgemein',
                'mention': '<@&1294019239132397679> <@&1317242844670333058>',
                'description': 'Allgemeine Anfragen und Informationen'
            },
            'it-support@klinikumhamburg.de': {
                'category': '💻 IT-Support',
                'mention': '<@1159858219305410632>',
                'description': 'Technische Probleme und IT-Anfragen'
            }
        }
        
        # Prüfe alle Empfänger-Adressen
        for recipient in all_recipients:
            # Extrahiere E-Mail-Adresse aus "Name <email@domain.com>" Format
            email_match = re.search(r'[\w\.-]+@[\w\.-]+', recipient.lower())
            if email_match:
                email_addr = email_match.group(0)
                if email_addr in email_categories:
                    return email_categories[email_addr]
        
        # Fallback: Allgemein
        return {
            'category': '📧 Allgemein',
            'mention': None,
            'description': 'Allgemeine E-Mail'
        }
    
    def _is_payment_confirmation(self, subject, body):
        """Prüft ob es eine Zahlungsbestätigung ist"""
        payment_keywords = [
            'überweisung', 'zahlung', 'betrag', 'rechnung', 'bezahlt',
            'KH-HH-', 'verwendungszweck', 'iban', 'überwiesen'
        ]
        
        text = (subject + " " + body).lower()
        return any(keyword in text for keyword in payment_keywords)
    
    async def _handle_payment_confirmation(self, sender, subject, body, recipients):
        """Behandelt Zahlungsbestätigungen"""
        # Extrahiere Rechnungsnummer falls vorhanden
        rechnungsnummer = self._extract_rechnungsnummer(body)
        
        embed = discord.Embed(
            title="💳 Zahlungsbestätigung eingegangen",
            description="Eine mögliche Zahlungsbestätigung wurde per E-Mail empfangen.",
            color=0x00ff00  # Grün
        )
        
        embed.add_field(
            name="📧 Absender",
            value=sender,
            inline=True
        )
        
        embed.add_field(
            name="📬 Empfänger",
            value=self._format_recipients_display(recipients),
            inline=True
        )
        
        embed.add_field(
            name="📋 Betreff",
            value=subject,
            inline=False
        )
        
        if rechnungsnummer:
            embed.add_field(
                name="🔢 Rechnungsnummer",
                value=f"`{rechnungsnummer}`",
                inline=False
            )
        
        embed.add_field(
            name="📄 Nachricht (Auszug)",
            value=f"```{body[:500]}```",
            inline=False
        )
        
        # Kategorisierung basierend auf Empfänger
        recipient_category = self._categorize_by_recipient(recipients)
        embed.add_field(
            name="🏷️ Kategorie",
            value=f"{recipient_category['category']}\n*{recipient_category['description']}*",
            inline=False
        )
        
        embed.set_footer(text=f"©️ Klinikum Hamburg E-Mail System | {datetime.now().strftime('%d.%m.%Y %H:%M')}")
        
        # Ermittle richtigen Kanal basierend auf E-Mail-Adresse
        recipient_email = EMAIL_CONFIG['EMAIL']  # Standard-E-Mail als Fallback
        
        # Debug: Zeige recipients Format
        print(f"🔍 Debug recipients: {recipients} (Type: {type(recipients)})")
        
        if recipients:
            try:
                if isinstance(recipients, dict):
                    # recipients ist ein Dictionary mit 'to', 'cc', 'bcc', 'delivered_to'
                    if 'to' in recipients and recipients['to']:
                        # Extrahiere E-Mail aus Format: '"name@domain.com" <name@domain.com>'
                        to_email = recipients['to'][0]
                        if '<' in to_email and '>' in to_email:
                            # Format: '"finanzen@klinikumhamburg.de" <finanzen@klinikumhamburg.de>'
                            recipient_email = to_email.split('<')[1].split('>')[0].strip()
                        else:
                            recipient_email = str(to_email).strip()
                elif isinstance(recipients, list) and len(recipients) > 0:
                    recipient_email = str(recipients[0]).strip()
                elif isinstance(recipients, str):
                    recipient_email = recipients.strip()
                else:
                    print(f"⚠️ Unerwartetes recipients Format: {type(recipients)}")
            except Exception as e:
                print(f"⚠️ Fehler beim Extrahieren der Empfänger-E-Mail: {e}")
        
        channel_id = get_channel_for_email(recipient_email)
        channel = self.bot.get_channel(channel_id)
        
        print(f"📧 Sende Zahlungseingang an Kanal {channel_id} für E-Mail {recipient_email}")
        
        if channel:
            # Sende Rollen-Mention falls vorhanden
            mention_text = "🎉 **ZAHLUNGSEINGANG MÖGLICH**"
            if recipient_category['mention']:
                mention_text += f" {recipient_category['mention']}"
            
            await channel.send(mention_text, embed=embed)
    
    async def _handle_general_email(self, sender, subject, body, date, recipients):
        """Behandelt allgemeine E-Mails mit Reply-Button"""
        # Generiere eindeutige E-Mail-ID
        email_id = str(uuid.uuid4())
        
        # E-Mail-Daten für Reply-System
        email_data = {
            'id': email_id,
            'sender': sender,
            'subject': subject,
            'body': body,
            'date': date,
            'recipients': recipients
        }
        
        # Speichere E-Mail-Daten für persistente Verwendung
        self._save_email_data(email_data)
        
        embed = discord.Embed(
            title="📧 Neue E-Mail empfangen",
            description="Eine neue E-Mail ist im Klinikum-Postfach eingegangen.",
            color=KLINIKUM_COLOR
        )
        
        embed.add_field(
            name="👤 Absender",
            value=sender,
            inline=True
        )
        
        embed.add_field(
            name="📅 Datum",
            value=date,
            inline=True
        )
        
        embed.add_field(
            name="📬 Empfänger",
            value=self._format_recipients_display(recipients),
            inline=False
        )
        
        embed.add_field(
            name="📋 Betreff",
            value=subject,
            inline=False
        )
        
        embed.add_field(
            name="📄 Nachricht (Auszug)",
            value=f"```{body[:800]}```",
            inline=False
        )
        
        # Kategorisiere E-Mail basierend auf Empfänger
        recipient_category = self._categorize_by_recipient(recipients)
        
        # Zusätzliche Kategorisierung basierend auf Inhalt
        content_category = self._categorize_email(subject, body)
        
        category_text = recipient_category['category']
        if content_category and content_category != '📧 Allgemein':
            category_text += f" | {content_category}"
        
        embed.add_field(
            name="🏷️ Kategorie",
            value=f"{category_text}\n*{recipient_category['description']}*",
            inline=False
        )
        
        embed.set_footer(text=f"©️ Klinikum Hamburg E-Mail System | {datetime.now().strftime('%d.%m.%Y %H:%M')}")
        
        # Erstelle Reply-View mit spezifischer Custom-ID
        reply_view = EmailReplyView(email_data)
        
        # Ermittle richtigen Kanal basierend auf E-Mail-Adresse
        recipient_email = EMAIL_CONFIG['EMAIL']  # Standard-E-Mail als Fallback
        
        # Debug: Zeige recipients Format
        print(f"🔍 Debug recipients: {recipients} (Type: {type(recipients)})")
        
        if recipients:
            try:
                if isinstance(recipients, dict):
                    # recipients ist ein Dictionary mit 'to', 'cc', 'bcc', 'delivered_to'
                    if 'to' in recipients and recipients['to']:
                        # Extrahiere E-Mail aus Format: '"name@domain.com" <name@domain.com>'
                        to_email = recipients['to'][0]
                        if '<' in to_email and '>' in to_email:
                            # Format: '"finanzen@klinikumhamburg.de" <finanzen@klinikumhamburg.de>'
                            recipient_email = to_email.split('<')[1].split('>')[0].strip()
                        else:
                            recipient_email = str(to_email).strip()
                elif isinstance(recipients, list) and len(recipients) > 0:
                    recipient_email = str(recipients[0]).strip()
                elif isinstance(recipients, str):
                    recipient_email = recipients.strip()
                else:
                    print(f"⚠️ Unerwartetes recipients Format: {type(recipients)}")
            except Exception as e:
                print(f"⚠️ Fehler beim Extrahieren der Empfänger-E-Mail: {e}")
        
        channel_id = get_channel_for_email(recipient_email)
        channel = self.bot.get_channel(channel_id)
        
        print(f"📧 Sende allgemeine E-Mail an Kanal {channel_id} für E-Mail {recipient_email}")
        
        if channel:
            # Sende Rollen-Mention falls vorhanden
            mention_text = ""
            if recipient_category['mention']:
                mention_text = recipient_category['mention']
            
            if mention_text:
                await channel.send(mention_text, embed=embed, view=reply_view)
            else:
                await channel.send(embed=embed, view=reply_view)
    
    def _save_email_data(self, email_data):
        """Speichert E-Mail-Daten für persistente Verwendung"""
        try:
            os.makedirs('data', exist_ok=True)
            emails_file = 'data/email_data.json'
            
            emails = {}
            if os.path.exists(emails_file):
                with open(emails_file, 'r', encoding='utf-8') as f:
                    emails = json.load(f)
            
            emails[email_data['id']] = email_data
            
            with open(emails_file, 'w', encoding='utf-8') as f:
                json.dump(emails, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            print(f"Fehler beim Speichern der E-Mail-Daten: {e}")
    
    def _extract_rechnungsnummer(self, text):
        """Extrahiert Rechnungsnummer aus E-Mail Text"""
        # Suche nach KH-HH- Pattern
        pattern = r'KH-HH-\d{8}-[A-Z]{3}-\d{6}'
        match = re.search(pattern, text)
        return match.group(0) if match else None
    
    def _categorize_email(self, subject, body):
        """Kategorisiert E-Mails basierend auf Inhalt"""
        text = (subject + " " + body).lower()
        
        categories = {
            "💳 Zahlung/Rechnung": ["zahlung", "rechnung", "überweisung", "betrag", "iban"],
            "❓ Patientenanfrage": ["patient", "termin", "behandlung", "arzt", "sprechstunde"],
            "📋 Verwaltung": ["verwaltung", "personal", "dokument", "bescheinigung"],
            "🚨 Notfall": ["notfall", "dringend", "eilig", "sofort", "urgent"],
            "📞 Kontakt": ["kontakt", "telefon", "erreichbar", "sprechen"],
            "💼 Geschäftlich": ["angebot", "rechnung", "vertrag", "kooperation"]
        }
        
        for category, keywords in categories.items():
            if any(keyword in text for keyword in keywords):
                return category
        
        return "📧 Allgemein"
    
    def stop_monitoring(self):
        """Stoppt das E-Mail Monitoring"""
        self.running = False
        print("📧 E-Mail Monitor gestoppt.")

# Auto-Reply Funktionen
async def send_auto_reply(sender_email, subject, original_body):
    """Sendet automatische Antwort"""
    try:
        # Auto-Reply Text
        reply_body = f"""
Sehr geehrte Damen und Herren,

vielen Dank für Ihre E-Mail an das Städtische Klinikum Hamburg.

Ihre Nachricht wurde erfolgreich empfangen und wird schnellstmöglich bearbeitet.

Für Rechnungsangelegenheiten wenden Sie sich bitte an:
📧 E-Mail: finanzen@klinikumhamburg.de
🕒 Öffnungszeiten: Mo-Fr 8:00-16:00

Mit freundlichen Grüßen
Ihr Team vom Städtischen Klinikum Hamburg

---
EHRN | Städtisches Klinikum Hamburg
Groß-Sand 1 | 20246 Hamburg
Web: www.klinikumhamburg.de

Diese E-Mail wurde automatisch generiert.
        """
        
        # E-Mail erstellen
        msg = MIMEMultipart()
        msg['From'] = EMAIL_CONFIG['EMAIL']
        msg['To'] = sender_email
        msg['Subject'] = f"Re: {subject}"
        
        msg.attach(MIMEText(reply_body, 'plain', 'utf-8'))
        
        # E-Mail senden
        server = smtplib.SMTP(EMAIL_CONFIG['SMTP_SERVER'], EMAIL_CONFIG['SMTP_PORT'])
        server.starttls()
        server.login(EMAIL_CONFIG['EMAIL'], EMAIL_CONFIG['PASSWORD'])
        server.send_message(msg)
        server.quit()
        
        print(f"✅ Auto-Reply gesendet an: {sender_email}")
        
    except Exception as e:
        print(f"❌ Fehler beim Senden der Auto-Reply: {e}")

# Warnung falls direkt ausgeführt
if __name__ == "__main__":
    print("⚠️  WARNUNG: email_monitor.py sollte nicht direkt ausgeführt werden!")
    print("📋 Dieses Modul wird automatisch vom Bot geladen.")
    print("🚀 Starte stattdessen: python main.py")
    print("📧 Das E-Mail-System läuft dann automatisch im Hintergrund.")
