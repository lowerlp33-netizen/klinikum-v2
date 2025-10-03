import discord
from discord.ext import commands
from discord import app_commands
import datetime
import asyncio
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT, TA_CENTER
from reportlab.lib import colors
import io
import os
from config import *
from dotenv import load_dotenv

load_dotenv()


# Globale Funktion für E-Mail-Reply-Interactions
async def handle_email_reply_interaction(interaction: discord.Interaction):
    """Behandelt E-Mail-Reply-Button-Interactions"""
    try:
        # Extrahiere E-Mail-ID aus der Custom-ID
        custom_id = interaction.data.get('custom_id', '')
        if custom_id and custom_id.startswith('email_reply_'):
            email_id = custom_id.replace('email_reply_', '')
            
            # Lade E-Mail-Daten aus Datei
            email_data = load_email_data(email_id)
            
            if email_data:
                # Prüfe ob bereits geantwortet wurde
                if is_already_replied(email_id):
                    await interaction.response.send_message(
                        "❌ Auf diese E-Mail wurde bereits geantwortet!", 
                        ephemeral=True
                    )
                    return
                
                # Importiere Modal aus email_monitor
                from email_monitor import EmailReplyModal, EmailReplyView
                
                # Erstelle temporäre View für diese E-Mail
                temp_view = EmailReplyView(email_data)
                
                # Öffne Reply-Modal
                modal = EmailReplyModal(email_data, temp_view)
                await interaction.response.send_modal(modal)
            else:
                await interaction.response.send_message(
                    "❌ E-Mail-Daten nicht gefunden. Möglicherweise ist die E-Mail zu alt.",
                    ephemeral=True
                )
        else:
            await interaction.response.send_message(
                "⚠️ Ungültige E-Mail-ID. Bitte verwenden Sie die neuen E-Mail-Nachrichten.",
                ephemeral=True
            )
    except Exception as e:
        print(f"Fehler bei E-Mail-Reply-Interaction: {e}")
        try:
            await interaction.response.send_message(
                "❌ Fehler beim Verarbeiten der E-Mail-Antwort.",
                ephemeral=True
            )
        except:
            pass

def load_email_data(email_id):
    """Lädt E-Mail-Daten aus Datei"""
    try:
        import json
        import os
        
        emails_file = 'data/email_data.json'
        if os.path.exists(emails_file):
            with open(emails_file, 'r', encoding='utf-8') as f:
                emails = json.load(f)
            return emails.get(email_id)
    except Exception as e:
        print(f"Fehler beim Laden der E-Mail-Daten: {e}")
    return None

def is_already_replied(email_id):
    """Prüft ob bereits auf diese E-Mail geantwortet wurde"""
    try:
        import json
        import os
        
        replies_file = 'data/email_replies.json'
        if os.path.exists(replies_file):
            with open(replies_file, 'r', encoding='utf-8') as f:
                replies = json.load(f)
            return email_id in replies
    except Exception as e:
        print(f"Fehler beim Prüfen der Antworten: {e}")
    return False

# Persistente Tutorial Views (Global)
class PersistentEconomyTutorialView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Tutorial", emoji="ℹ️", style=discord.ButtonStyle.primary, custom_id='economy_tutorial_detailed')
    async def tutorial_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        tutorial_embed = discord.Embed(
            title="💰 Economy Zahlungs-Tutorial",
            description="**Schritt-für-Schritt Anleitung zur Zahlung:**",
            color=KLINIKUM_COLOR
        )
        
        tutorial_embed.add_field(
            name="1️⃣ Geld abheben",
            value="```\n.with [BETRAG]\n```\n📋 *Ersetzt [BETRAG] mit dem Rechnungsbetrag*",
            inline=False
        )
        
        tutorial_embed.add_field(
            name="2️⃣ Zahlung senden",
            value="```\n.pay [BETRAG] 1381946657167507457\n```\n📋 *Ersetzt [BETRAG] mit dem Rechnungsbetrag*",
            inline=False
        )
        
        tutorial_embed.add_field(
            name="ℹ️ Wichtige Hinweise",
            value="• **Zahlungsfrist:** 7 Tage\n• **Bei Geldmangel:** `.work` oder `.collect` verwenden\n• **Support:** Bei Problemen im Economy Channel melden",
            inline=False
        )
        
        await interaction.response.send_message(embed=tutorial_embed, ephemeral=True)

class PersistentEconomyTutorialViewSimple(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)
    
    @discord.ui.button(label="Tutorial", emoji="ℹ️", style=discord.ButtonStyle.primary, custom_id='economy_tutorial_simple')
    async def tutorial_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        tutorial_embed = discord.Embed(
            title="💰 Economy Zahlungs-Tutorial",
            description="**Schritt-für-Schritt Anleitung zur Zahlung:**",
            color=KLINIKUM_COLOR
        )
        
        tutorial_embed.add_field(
            name="1️⃣ Geld abheben",
            value="```\n.with [BETRAG]\n```\n📋 *Ersetzt [BETRAG] mit dem Rechnungsbetrag*",
            inline=False
        )
        
        tutorial_embed.add_field(
            name="2️⃣ Zahlung senden",
            value="```\n.pay [BETRAG] 1381946657167507457\n```\n📋 *Ersetzt [BETRAG] mit dem Rechnungsbetrag*",
            inline=False
        )
        
        tutorial_embed.add_field(
            name="ℹ️ Wichtige Hinweise",
            value="• **Zahlungsfrist:** 7 Tage\n• **Bei Geldmangel:** `.work` oder `.collect` verwenden\n• **Support:** Bei Problemen im Economy Channel melden",
            inline=False
        )
        
        await interaction.response.send_message(embed=tutorial_embed, ephemeral=True)

# Bot Setup
intents = discord.Intents.default()
intents.message_content = True
intents.guilds = True
intents.members = True

bot = commands.Bot(command_prefix='!', intents=intents)

# Dienstleistungen mit Preisen
DIENSTLEISTUNGEN = {
    "Stationäre Leistungen (Aufenthalt)": {
        "Allgemeine Pflege": 2000,
        "Stationärer Aufenthalt": 1000
    },
    "Ärztliche Leistungen": {
        "Aufnahmeuntersuchung": 1500
    },
    "Operationen und Eingriffe": {
        "Chirurgischer Eingriff Klein": 4000,
        "Chirurgischer Eingriff Groß": 6000,
        "OP-Materialien": 2000,
        "Schienen": 1000
    },
    "Diagnostik": {
        "Ultraschall": 1000,
        "Röntgen": 1500,
        "CT": 1500,
        "MRT": 1500,
        "EKG/Monitoring": 500
    },
    "Medikamentöse Versorgung": {
        "Medikamente": 800,
        "Infusionen": 500,
        "Bluttransfusionen": 1200,
        "Salben": 600
    },
    "Materialverbrauch / Sachkosten": {
        "Verbandmaterial": 500,
        "Zugang": 250,
        "Katheter": 700,
        "Gehhilfen": 600,
        "Rollstuhl": 1500
    },
    "Fahrdienst": {
        "Fahrt andere Elbseite": 3000,
        "Fahrt KH Elbseite": 2000
    }
}

def get_timestamp():
    """Gibt den aktuellen Discord Timestamp zurück"""
    return datetime.datetime.now()

def get_german_date():
    """Gibt das aktuelle Datum im deutschen Format zurück"""
    now = datetime.datetime.now()
    return now.strftime("%d.%m.%Y")

def format_german_currency(amount):
    """Formatiert Beträge im deutschen Format ohne unnötige Dezimalstellen"""
    if isinstance(amount, (int, float)):
        # Prüfe ob es eine ganze Zahl ist
        if amount == int(amount):
            # Ganze Zahl - formatiere mit Tausendertrennzeichen
            return f"{int(amount):,}".replace(",", ".")
        else:
            # Dezimalzahl - formatiere mit 2 Nachkommastellen
            return f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return str(amount)

@bot.event
async def on_interaction(interaction: discord.Interaction):
    """Behandelt alle Interactions, inklusive persistente E-Mail-Reply-Buttons"""
    if interaction.type == discord.InteractionType.component:
        custom_id = interaction.data.get('custom_id', '')
        
        # Behandle E-Mail-Reply-Buttons
        if custom_id.startswith('email_reply_'):
            await handle_email_reply_interaction(interaction)
            return
    
    # Für andere Interactions - lass Discord.py sie normal verarbeiten
    # Keine weitere Verarbeitung nötig, da Views automatisch behandelt werden

@bot.event
async def on_ready():
    print(f'{bot.user} ist online!')
    try:
        synced = await bot.tree.sync()
        print(f'Synced {len(synced)} command(s)')
    except Exception as e:
        print(f'Failed to sync commands: {e}')
    
    # Registriere persistente Views
    bot.add_view(RechnungStartView())
    bot.add_view(PersistentEconomyTutorialView())
    bot.add_view(PersistentEconomyTutorialViewSimple())
    print("🔄 Persistente Views registriert (E-Mail-Replies via on_interaction)")
    
    # Starte E-Mail Monitor
    try:
        from email_monitor import EmailMonitor
        email_monitor = EmailMonitor(bot)
        await email_monitor.start_monitoring()
        print("📧 E-Mail Monitor erfolgreich gestartet!")
    except Exception as e:
        print(f"⚠️ E-Mail Monitor konnte nicht gestartet werden: {e}")
        print("💡 Tipp: Konfiguriere EMAIL_CONFIG in email_monitor.py")

@bot.command(name='rechnung')
async def rechnung_command(ctx):
    """Startet den Rechnungsprozess"""
    # Versuche die ursprüngliche Nachricht zu löschen
    try:
        await ctx.message.delete()
    except discord.NotFound:
        # Nachricht existiert bereits nicht mehr
        pass
    except discord.Forbidden:
        # Bot hat keine Berechtigung zum Löschen
        pass
    except Exception as e:
        # Andere Fehler loggen aber nicht abbrechen
        print(f"Warnung: Konnte Nachricht nicht löschen: {e}")
    
    # Erstelle das Embed
    embed = discord.Embed(
        title="Rechnung ausstellen",
        description="Nutze den Button unter diesem Embed um eine Rechnung auszustellen.",
        color=KLINIKUM_COLOR
    )
    embed.set_footer(text="©️ Städtisches Klinikum Hamburg")
    
    # Erstelle den Button
    view = RechnungStartView()
    
    # Sende das Embed mit Button
    await ctx.send(embed=embed, view=view)

class RechnungStartView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)  # Persistent - kein Timeout
    
    @discord.ui.button(label='Rechnung ausstellen', style=discord.ButtonStyle.danger, custom_id='rechnung_start_button')
    async def rechnung_button(self, interaction: discord.Interaction, button: discord.ui.Button):
        # Erstelle das Dropdown für Dienstleistungen als private Antwort
        view = DienstleistungView()
        await interaction.response.send_message(
            content="Wählen Sie die Dienstleistungen aus.",
            view=view,
            ephemeral=True
        )

class DienstleistungSelect(discord.ui.Select):
    def __init__(self):
        # Erstelle Optionen für alle Dienstleistungen
        options = []
        for kategorie, leistungen in DIENSTLEISTUNGEN.items():
            for leistung, preis in leistungen.items():
                options.append(discord.SelectOption(
                    label=f"{leistung} | {preis}€",
                    value=f"{kategorie}:{leistung}:{preis}",
                    description=f"Kategorie: {kategorie}"
                ))
        
        super().__init__(
            placeholder="Wählen Sie Dienstleistungen aus...",
            min_values=1,
            max_values=len(options),
            options=options
        )
    
    async def callback(self, interaction: discord.Interaction):
        # Speichere ausgewählte Dienstleistungen
        selected_services = []
        total_price = 0
        
        for value in self.values:
            kategorie, leistung, preis = value.split(':')
            selected_services.append({
                'kategorie': kategorie,
                'leistung': leistung,
                'preis': int(preis)
            })
            total_price += int(preis)
        
        
        # Wechsle zur Benutzerauswahl mit modernem Select Menu
        view = BenutzerauswahlView(selected_services, total_price)
        await interaction.response.edit_message(
            content="👥 **Schritt 2:** Wählen Sie den Rechnungsempfänger aus.",
            view=view
        )

class DienstleistungView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=300)
        self.add_item(DienstleistungSelect())

class BenutzerauswahlView(discord.ui.View):
    def __init__(self, selected_services, total_price):
        super().__init__(timeout=300)
        self.selected_services = selected_services
        self.total_price = total_price
        self.add_item(BenutzerSelect(selected_services, total_price))

class BenutzerSelect(discord.ui.UserSelect):
    def __init__(self, selected_services, total_price):
        self.selected_services = selected_services
        self.total_price = total_price
        super().__init__(
            placeholder="🔍 Suchen Sie nach einem Benutzer...",
            min_values=1,
            max_values=1
        )
    
    async def callback(self, interaction: discord.Interaction):
        selected_user = self.values[0]
        
        # Öffne erweiterte Rechnungsdetails Modal
        modal = ErweiterteRechnungsdetailsModal(
            self.selected_services, 
            self.total_price, 
            selected_user
        )
        await interaction.response.send_modal(modal)

class ErweiterteRechnungsdetailsModal(discord.ui.Modal, title='📋 Vollständige Rechnungsdetails'):
    def __init__(self, selected_services, total_price, selected_user):
        super().__init__()
        self.selected_services = selected_services
        self.total_price = total_price
        self.selected_user = selected_user
    
    empfaenger_ic = discord.ui.TextInput(
        label='🏥 IC Name des Patienten',
        placeholder='z.B. Dr. Max Mustermann, Maria Schmidt, etc.',
        required=True,
        max_length=100
    )
    
    aussteller_ic = discord.ui.TextInput(
        label='👨‍⚕️ Ihr IC Name (Behandelnde Fachkraft)',
        placeholder='z.B. Dr. Anna Müller, Schwester Lisa, etc.',
        required=True,
        max_length=100
    )
    
    versicherungsart = discord.ui.TextInput(
        label='🏛️ Versicherungsart',
        placeholder='Privatpatient, Gesetzlich versichert, Selbstzahler, etc.',
        required=True,
        max_length=50
    )
    
    abteilung = discord.ui.TextInput(
        label='🏥 Abteilung/Fachbereich',
        placeholder='z.B. Chirurgie, Innere Medizin, Notaufnahme, etc.',
        required=True,
        max_length=100
    )
    
    aufenthaltsdauer = discord.ui.TextInput(
        label='📅 Aufenthaltsdauer in Tagen',
        placeholder='z.B. 1, 3, 7 (Standard: 1 Tag)',
        required=False,
        max_length=3,
        default='1'
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        # Erstelle "Rechnung erstellt" Embed
        embed = discord.Embed(
            title="✅ Rechnung erfolgreich erstellt",
            color=DISCORD_BLUE
        )
        embed.set_footer(text=f"©️ Städtisches Klinikum Hamburg {get_timestamp().strftime('%d.%m.%Y %H:%M')}")
        
        # Sende Rechnung in den Rechnungskanal
        rechnung_channel = bot.get_channel(RECHNUNG_CHANNEL_ID)
        if rechnung_channel:
            # Aufenthaltsdauer verarbeiten
            try:
                aufenthalt_tage = int(self.aufenthaltsdauer.value) if self.aufenthaltsdauer.value.strip() else 1
                if aufenthalt_tage < 1:
                    aufenthalt_tage = 1
            except ValueError:
                aufenthalt_tage = 1
            
            rechnung_message, website_url = await self.send_rechnung(
                rechnung_channel, 
                interaction.user, 
                self.selected_user, 
                self.empfaenger_ic.value, 
                self.aussteller_ic.value,
                self.versicherungsart.value,
                self.abteilung.value,
                aufenthalt_tage
            )
            
            # Update Embed mit Link zur Rechnung
            if website_url:
                embed.description = f"""
**Patient:** {self.empfaenger_ic.value}
**Behandelnde Fachkraft:** {self.aussteller_ic.value}
**Versicherung:** {self.versicherungsart.value}
**Abteilung:** {self.abteilung.value}
**Gesamtbetrag:** {format_german_currency(self.total_price)} €

📄 [Rechnung im Discord anzeigen]({rechnung_message.jump_url})
🌐 [Rechnung auf Website anzeigen]({website_url})
"""
            else:
                embed.description = f"Ihre Rechnung wurde [erstellt]({rechnung_message.jump_url})."
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message("❌ Fehler: Rechnungskanal nicht gefunden!", ephemeral=True)
    
    async def send_rechnung(self, channel, aussteller, empfaenger, empfaenger_ic, aussteller_ic, versicherungsart, abteilung, aufenthalt_tage=1):
        # Rechnung Embed im ursprünglichen Format
        embed = discord.Embed(
            title="Rechnung",
            description=f"""Sehr geehrte/r Patient/in,

hiermit erhalten Sie Ihre Rechnung zu Ihrem Aufenthalt bei uns im Städtischen Klinikum.
Bitte lesen Sie sich alles genau durch und begleichen Sie Ihre Rechnung schnellstmöglich. 
Eine vollständige Rechnung befindet sich im Thread unter dieser Nachricht.


**__Rechnungsinhalte:__**

**Empfänger:** {empfaenger_ic}
**Behandelnde Fachkraft:** {aussteller_ic}
**Behandlungsdatum:** {get_german_date()}
**Rechnungspreis:** {format_german_currency(self.total_price)} €


Die Gesamtsumme muss mit einem Beweis im unten erstellten Thread an unser Firmenkonto (<@{FIRMENKONTO_USER_ID}>) gesendet werden.
Sie haben sieben Tage Zeit die Rechnung zu bezahlen.
Wenn Sie dies bis dahin nicht getan haben, werden wir rechtliche Schritte gegen Sie einleiten.

Mit freundlichen Grüßen
{aussteller.mention}
~Finanzverwaltung des Klinikums
EHRN | Städtisches Klinikum Hamburg""",
            color=KLINIKUM_COLOR
        )
        embed.set_footer(text=f"©️ Städtisches Klinikum Hamburg {get_timestamp().strftime('%d.%m.%Y %H:%M')}")
        embed.set_image(url=BANNER_URL)
        
        # Sende Rechnung
        message_content = f"{empfaenger.mention}, Sie haben eine Rechnung erhalten."
        rechnung_message = await channel.send(content=message_content, embed=embed)
        
        # Erstelle Thread
        thread = await rechnung_message.create_thread(name="Rechnung")
        
        # Generiere PDF und lade auf Website hoch
        try:
            pdf_buffer, rechnungsnummer = await self.generate_pdf(empfaenger_ic, aussteller_ic, versicherungsart, abteilung, aufenthalt_tage)
            if pdf_buffer:
                # Importiere Upload-Funktion
                from server import upload_pdf_to_server
                
                # PDF auf Website hochladen
                rechnung_data = {
                    'empfaenger_ic': empfaenger_ic,
                    'aussteller_ic': aussteller_ic,
                    'total_price': self.total_price,
                    'services': self.selected_services,
                    'rechnungsnummer': rechnungsnummer,
                    'versicherungsart': versicherungsart,
                    'abteilung': abteilung,
                    'besonderheiten': '',  # Entfernt
                    'empfaenger_discord': empfaenger.display_name,
                    'aussteller_discord': aussteller.display_name,
                    'thread_id': str(thread.id)  # Thread-ID vom manuell erstellten Thread
                }
                
                website_url = upload_pdf_to_server(pdf_buffer, rechnung_data)
                
                if website_url:
                    # Sende verbessertes Zahlungsinfo-Embed in Thread
                    payment_embed = discord.Embed(
                        title="💳 Detaillierte Zahlungsinformationen",
                        description="Hier finden Sie alle wichtigen Informationen zur Begleichung Ihrer Rechnung.",
                        color=KLINIKUM_COLOR
                    )
                    
                    # Patienteninfo
                    payment_embed.add_field(
                        name="👤 Patienteninformationen",
                        value=f"**Name:** {empfaenger_ic}\n**Discord:** {empfaenger.mention}\n**Versicherung:** {versicherungsart}",
                        inline=True
                    )
                    
                    # Behandlungsinfo
                    payment_embed.add_field(
                        name="🏥 Behandlungsinformationen",
                        value=f"**Fachkraft:** {aussteller_ic}\n**Abteilung:** {abteilung}\n**Datum:** {get_german_date()}",
                        inline=True
                    )
                    
                    # Rechnungsinfo
                    payment_embed.add_field(
                        name="💰 Rechnungsinformationen",
                        value=f"**Betrag:** {format_german_currency(self.total_price)} €\n**Positionen:** {len(self.selected_services)}\n**Zahlungsziel:** {(datetime.datetime.now() + datetime.timedelta(days=7)).strftime('%d.%m.%Y')}",
                        inline=True
                    )
                    
                    payment_embed.add_field(
                        name="💰 Economy Zahlung",
                        value=f"**Betrag:** `{format_german_currency(self.total_price)}` €\n**Empfänger:** <@1381946657167507457>\n**Zahlungskanal:** [Economy](https://discord.com/channels/1129169956743946323/1298664537674747937)",
                        inline=False
                    )
                    
                    payment_embed.add_field(
                        name="📋 Zahlungsanweisungen",
                        value="**1.** `.with {betrag}` - Geld abheben\n**2.** `.pay {betrag} 1381946657167507457` - Zahlung senden\n\n💡 **Klicke auf das ℹ️ für detaillierte Anweisungen!**",
                        inline=False
                    )
                    
                    payment_embed.add_field(
                        name="🌐 Rechnung online",
                        value=f"[📄 Vollständige Rechnung anzeigen]({website_url})\n[⬇️ PDF herunterladen]({website_url}/pdf)\n[📊 Alle Rechnungen anzeigen](http://localhost:8080/rechnungen)",
                        inline=False
                    )
                    
                    # Besonderheiten entfernt
                    
                    payment_embed.add_field(
                        name="⚠️ Wichtige Hinweise",
                        value="• **Zahlungsfrist:** 7 Tage\n• **Bei Geldmangel:** `.work` oder `.collect` verwenden\n• **Alternative:** Für Firma/Fraktion arbeiten\n• **Support:** Bei Problemen melden",
                        inline=False
                    )
                    
                    payment_embed.set_footer(
                        text=f"©️ Städtisches Klinikum Hamburg | Economy-System | {rechnungsnummer}"
                    )
                    
                    # Tutorial Button hinzufügen (Persistent)
                    class EconomyTutorialView(discord.ui.View):
                        def __init__(self, total_price):
                            super().__init__(timeout=None)
                            self.total_price = total_price
                        
                        @discord.ui.button(label="Tutorial", emoji="ℹ️", style=discord.ButtonStyle.primary, custom_id='economy_tutorial_detailed')
                        async def tutorial_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                            tutorial_embed = discord.Embed(
                                title="💰 Economy Zahlungs-Tutorial",
                                description="**Schritt-für-Schritt Anleitung zur Zahlung:**",
                                color=KLINIKUM_COLOR
                            )
                            
                            tutorial_embed.add_field(
                                name="1️⃣ Geld abheben",
                                value=f"```\n.with {int(self.total_price):,}\n```\n📋 *Klicken zum Kopieren*",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="2️⃣ Zahlung senden",
                                value=f"```\n.pay {int(self.total_price):,} 1381946657167507457\n```\n📋 *Klicken zum Kopieren*",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="💡 Bei zu wenig Geld",
                                value="**Geld verdienen:**\n• `.work` - Arbeiten gehen\n• `.collect` - Tägliche Belohnung\n• Für Firma/Fraktion arbeiten",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="🔗 Economy Channel",
                                value="[💰 Zum Economy Channel](https://discord.com/channels/1129169956743946323/1298664537674747937)",
                                inline=False
                            )
                            
                            await interaction.response.send_message(embed=tutorial_embed, ephemeral=True)
                    
                    await thread.send(embed=payment_embed, view=EconomyTutorialView(self.total_price))
                    return rechnung_message, website_url
                else:
                    await thread.send("⚠️ Fehler beim Hochladen der Rechnung auf die Website.")
            else:
                await thread.send("⚠️ PDF-Rechnung konnte nicht generiert werden.")
        except Exception as e:
            print(f"Fehler beim PDF Upload: {e}")
            await thread.send("⚠️ Fehler beim Verarbeiten der Rechnung.")
        
        return rechnung_message, "http://localhost:8080"
    
    async def generate_pdf(self, empfaenger_ic, aussteller_ic, versicherungsart, abteilung, aufenthalt_tage=1):
        """Generiert eine erweiterte PDF-Rechnung mit allen Details"""
        try:
            # Rechnungsnummer erstellen
            rechnungsnummer = f"KH-HH-{datetime.datetime.now().strftime('%Y%m%d')}-{empfaenger_ic[:3].upper()}-{datetime.datetime.now().strftime('%H%M%S')}"
            
            # PDF in Memory erstellen mit erweiterten Margins
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer, 
                pagesize=A4,
                rightMargin=50,
                leftMargin=50,
                topMargin=80,
                bottomMargin=80
            )
            story = []
            
            # Erweiterte Styles
            styles = getSampleStyleSheet()
            
            # Custom Styles erstellen
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
            
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#f2c50f'),
                fontName='Helvetica-Bold'
            )
            
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=styles['Heading2'],
                fontSize=14,
                spaceAfter=12,
                spaceBefore=20,
                textColor=colors.HexColor('#2c3e50'),
                fontName='Helvetica-Bold'
            )
            
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=10,
                spaceAfter=6,
                alignment=TA_JUSTIFY,
                fontName='Helvetica'
            )
            
            # === HEADER SECTION ===
            # Logo hinzufügen (falls vorhanden)
            logo_path = "KlinikumHamburg.png"
            if os.path.exists(logo_path):
                logo = Image(logo_path, width=120, height=60)
                klinikum_header = Paragraph("""
                <b><font size="16" color="#f2c50f">STÄDTISCHES KLINIKUM HAMBURG</font></b><br/>
                <font size="12" color="#2c3e50">Exzellenz in der Medizin seit 2024</font><br/>
                <font size="10">EHRN | Finanzverwaltung</font><br/>
                <font size="9">Groß-Sand 1 | 20246 Hamburg | Deutschland</font><br/>
                <font size="9">E-Mail: finanzen@klinikumhamburg.de</font>
                """, normal_style)
                
                header_table = Table([[logo, klinikum_header]], colWidths=[140, 350])
                header_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                    ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ]))
                story.append(header_table)
            
            story.append(Spacer(1, 30))
            
            # === RECHNUNG TITEL ===
            title = Paragraph("MEDIZINISCHE RECHNUNG", title_style)
            story.append(title)
            story.append(Spacer(1, 20))
            
            # === ERWEITERTE RECHNUNGSDETAILS ===
            current_time = datetime.datetime.now()
            zahlungsziel = current_time + datetime.timedelta(days=7)
            
            # Detaillierte Patienteninformationen
            left_details = Paragraph(f"""
            <b>Rechnungsnummer:</b><br/>
            <font color="#f2c50f">{rechnungsnummer}</font><br/><br/>
            
            <b>Rechnungsdatum:</b><br/>
            {get_german_date()}<br/><br/>
            
            <b>Behandlungsdatum:</b><br/>
            {get_german_date()}<br/><br/>
            
            <b>Zahlungsziel:</b><br/>
            <font color="red">{zahlungsziel.strftime('%d.%m.%Y')}</font><br/><br/>
            
            <b>Steuer-Nr.:</b><br/>
            DE123456789<br/><br/>
            
            <b>Umsatzsteuer-ID:</b><br/>
            DE987654321
            """, normal_style)
            
            right_details = Paragraph(f"""
            <b>Patient/in:</b><br/>
            <font size="12"><b>{empfaenger_ic}</b></font><br/><br/>
            
            <b>Behandelnde Fachkraft:</b><br/>
            <font size="12"><b>{aussteller_ic}</b></font><br/><br/>
            
            <b>Abteilung/Fachbereich:</b><br/>
            {abteilung}<br/><br/>
            
            <b>Versicherungsart:</b><br/>
            {versicherungsart}<br/><br/>
            
            <b>Aufenthaltsdauer:</b><br/>
            {datetime.datetime.now().strftime('%d.%m.%Y')} - {datetime.datetime.now().strftime('%d.%m.%Y')}<br/><br/>
            
            <b>Entlassungsgrund:</b><br/>
            Behandlung abgeschlossen
            """, normal_style)
            
            details_table = Table([[left_details, right_details]], colWidths=[250, 250])
            details_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
                ('LEFTPADDING', (0, 0), (-1, -1), 12),
                ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ('TOPPADDING', (0, 0), (-1, -1), 12),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            story.append(details_table)
            story.append(Spacer(1, 30))
            
            # Besonderheiten entfernt
            
            # === LEISTUNGEN SECTION ===
            story.append(Paragraph("ERBRACHTE LEISTUNGEN", header_style))
            story.append(Spacer(1, 15))
            
            # Detaillierte Leistungstabelle
            leistungen_data = [
                ['Pos.', 'Datum', 'Leistungsart', 'Beschreibung', 'Anzahl', 'Einzelpreis', 'MwSt.', 'Gesamtpreis']
            ]
            
            pos = 1
            subtotal = 0
            mwst_gesamt = 0
            
            for service in self.selected_services:
                einzelpreis = service['preis']
                mwst_satz = 19  # 19% MwSt
                mwst_betrag = round(einzelpreis * mwst_satz / 119, 2)  # MwSt aus Bruttopreis
                netto_preis = einzelpreis - mwst_betrag
                
                # Detaillierte Beschreibung basierend auf Kategorie
                beschreibung = self.get_service_description(service['leistung'], service['kategorie'])

                # Paragraph-Styles für mehrzeilige Texte
                desc_style = ParagraphStyle(
                    'DescriptionStyle',
                    fontSize=7,
                    leading=9,
                    alignment=TA_LEFT,
                    wordWrap='LTR'
                )
                cat_style = ParagraphStyle(
                    'CategoryStyle',
                    fontSize=7,
                    leading=9,
                    alignment=TA_CENTER,
                    wordWrap='LTR'
                )

                # Paragraphs für mehrzeilige Darstellung
                beschreibung_paragraph = Paragraph(beschreibung, desc_style)
                kategorie_paragraph = Paragraph(service['kategorie'], cat_style)

                leistungen_data.append([
                    f"{pos:02d}",
                    get_german_date(),
                    kategorie_paragraph,     # ← Statt service['kategorie']
                    beschreibung_paragraph,  # ← Statt beschreibung
                    "1x",
                    f"{format_german_currency(netto_preis)} €",
                    f"{mwst_satz}%",
                    f"{format_german_currency(einzelpreis)} €"
                ])
                
                subtotal += netto_preis
                mwst_gesamt += mwst_betrag
                pos += 1
            
            # Zwischensummen
            leistungen_data.append(['', '', '', '', '', '', 'Zwischensumme:', f"{format_german_currency(subtotal)} €"])
            leistungen_data.append(['', '', '', '', '', '', 'MwSt. (19%):', f"{format_german_currency(mwst_gesamt)} €"])
            leistungen_data.append(['', '', '', '', '', '', 'GESAMTSUMME:', f"{format_german_currency(self.total_price)} €"])
            
            leistungen_table = Table(leistungen_data, colWidths=[20, 50, 70, 180, 30, 55, 45, 70])
            leistungen_table.setStyle(TableStyle([
                # Header
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                
                # Datenzeilen
                ('BACKGROUND', (0, 1), (-1, -4), colors.white),
                ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
                ('ALIGN', (3, 1), (3, -4), 'LEFT'),  # Beschreibung linksbündig
                ('FONTNAME', (0, 1), (-1, -4), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -4), 8),
                
                # Summenzeilen
                ('BACKGROUND', (0, -3), (-1, -1), colors.HexColor('#f8f9fa')),
                ('FONTNAME', (0, -3), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -3), (-1, -1), 9),
                ('ALIGN', (6, -3), (6, -1), 'RIGHT'),
                ('ALIGN', (7, -3), (7, -1), 'RIGHT'),
                
                # Gesamtsumme hervorheben
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f2c50f')),
                ('TEXTCOLOR', (0, -1), (-1, -1), colors.black),
                ('FONTSIZE', (0, -1), (-1, -1), 10),
                
                # Rahmen
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('BOX', (0, 0), (-1, -1), 1, colors.black),
                
                # Padding
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(leistungen_table)
            story.append(Spacer(1, 30))
            
            # === ZAHLUNGSINFORMATIONEN ===
            story.append(Paragraph("ZAHLUNGSINFORMATIONEN", header_style))
            
            payment_info = Paragraph(f"""
            <b>Zahlungsbetrag:</b> <font size="14" color="#f2c50f"><b>{format_german_currency(self.total_price)} €</b></font><br/>
            <b>Zahlungsziel:</b> <font color="red">{zahlungsziel.strftime('%d.%m.%Y')} (7 Tage)</font><br/><br/>
            
            <b>Economy-Zahlung:</b><br/>
            Empfänger: Klinikum Hamburg (ID: 1381946657167507457)<br/>
            Discord Economy Channel: #economy<br/>
            Server: Klinikum Hamburg Discord<br/><br/>
            
            <b>Zahlungsanweisungen:</b><br/>
            1. <font face="Courier"><b>.with {int(self.total_price):,}</b></font> - Geld abheben<br/>
            2. <font face="Courier"><b>.pay {int(self.total_price):,} 1381946657167507457</b></font> - Zahlung senden<br/><br/>
            
            <b>Bei zu wenig Geld:</b><br/>
            • <font face="Courier">.work</font> - Arbeiten gehen<br/>
            • <font face="Courier">.collect</font> - Tägliche Belohnung<br/>
            • Für Firma/Fraktion arbeiten<br/><br/>
            
            <b>Wichtige Hinweise:</b><br/>
            • Zahlung erfolgt über das Discord Economy-System<br/>
            • Bei Fragen zur Rechnung wenden Sie sich an unsere Finanzverwaltung<br/>
            • Diese Rechnung wurde maschinell erstellt und ist ohne Unterschrift gültig<br/>
            • Bei Zahlungsverzug werden Mahngebühren und Verzugszinsen erhoben<br/>
            • Nach Ablauf des Zahlungsziels behalten wir uns rechtliche Schritte vor
            """, normal_style)
            story.append(payment_info)
            story.append(Spacer(1, 30))
            
            # === RECHTLICHE HINWEISE ===
            story.append(Paragraph("RECHTLICHE HINWEISE", header_style))
            
            small_style = ParagraphStyle(
                'SmallText',
                parent=styles['Normal'],
                fontSize=8,
                textColor=colors.grey,
                fontName='Helvetica'
            )
            
            legal_info = Paragraph("""
            <b>Datenschutz:</b> Ihre Daten werden gemäß DSGVO verarbeitet und nicht an Dritte weitergegeben.<br/>
            <b>Widerspruchsrecht:</b> Sie haben das Recht, binnen 14 Tagen gegen diese Rechnung Widerspruch einzulegen.<br/>
            <b>Gerichtsstand:</b> Für alle Streitigkeiten ist das Amtsgericht Hamburg zuständig.<br/>
            <b>Salvatorische Klausel:</b> Sollten einzelne Bestimmungen unwirksam sein, bleibt der Rest gültig.<br/>
            <b>Aufbewahrungspflicht:</b> Diese Rechnung ist 10 Jahre aufzubewahren (§ 147 AO).
            """, small_style)
            story.append(legal_info)
            story.append(Spacer(1, 40))
            
            # === FOOTER ===
            current_time = datetime.datetime.now()
            footer_text = Paragraph(f"""
            <b>Mit freundlichen Grüßen</b><br/>
            Finanzverwaltung des Städtischen Klinikums Hamburg<br/>
            EHRN | Städtisches Klinikum Hamburg<br/><br/>
            
            <font size="8" color="grey">
            Geschäftsführung: Prof. Dr. med. Lower Schaf, Prof. Dr. med. Jonas Schaf<br/>
            Handelsregister: HRB 123456 Hamburg | Steuernummer: 17/123/45678<br/>
            Umsatzsteuer-ID: DE987654321 | Gläubiger-ID: DE98ZZZ00000123456<br/>
            Erstellt am: {current_time.strftime('%d.%m.%Y um %H:%M:%S')} | Seite 1 von 1
            <br/>
            <br/>
            Hinweis: Alle Angaben sind fiktiv.
            </font>
            """, normal_style)
            story.append(footer_text)
            
            # PDF erstellen
            doc.build(story)
            buffer.seek(0)
            
            # Buffer und Rechnungsnummer zurückgeben
            return buffer, rechnungsnummer
            
        except Exception as e:
            print(f"Fehler beim PDF erstellen: {e}")
            return None, None
    
    def get_service_description(self, leistung, kategorie):
        """Gibt detaillierte Beschreibungen für Leistungen zurück"""
        descriptions = {
            # Stationäre Leistungen
            "Allgemeine Pflege": "Umfassende pflegerische Betreuung inkl. Grundpflege, Medikamentengabe und Überwachung",
            "Stationärer Aufenthalt": "Unterbringung im Mehrbettzimmer inkl. Verpflegung und Reinigung",
            
            # Ärztliche Leistungen
            "Aufnahmeuntersuchung": "Ausführliche Anamnese, körperliche Untersuchung und Behandlungsplanung",
            
            # Operationen
            "Chirurgischer Eingriff Klein": "Kleinere operative Maßnahme unter Lokalanästhesie",
            "Chirurgischer Eingriff Groß": "Umfangreiche Operation unter Vollnarkose mit Nachbetreuung",
            "OP-Materialien": "Sterile Instrumente, Nahtmaterial und Implantate",
            "Schienen": "Orthopädische Schienen zur Ruhigstellung und Heilungsförderung",
            
            # Diagnostik
            "Ultraschall": "Sonographische Untersuchung zur Organdarstellung",
            "Röntgen": "Radiologische Aufnahme zur Knochen- und Organdiagnostik",
            "CT": "Computertomographische Schnittbildgebung",
            "MRT": "Magnetresonanztomographie für detaillierte Weichteildarstellung",
            "EKG/Monitoring": "Elektrokardiogramm und kontinuierliche Herzüberwachung",
            
            # Medikamente
            "Medikamente": "Verschreibungspflichtige Arzneimittel nach ärztlicher Verordnung",
            "Infusionen": "Intravenöse Flüssigkeitsgabe und Elektrolytausgleich",
            "Bluttransfusionen": "Transfusion von Blutprodukten nach strenger Indikation",
            "Salben": "Topische Medikamente zur äußerlichen Anwendung",
            
            # Materialien
            "Verbandmaterial": "Sterile Wundauflagen, Kompressen und Fixiermaterial",
            "Zugang": "Venöser oder arterieller Gefäßzugang für Therapie",
            "Katheter": "Harnkatheter oder zentralvenöser Katheter",
            "Gehhilfen": "Krücken, Gehstützen oder Rollator zur Mobilisation",
            "Rollstuhl": "Rollstuhl für Transport und Mobilität",
            
            # Fahrdienst
            "Fahrt andere Elbseite": "Krankentransport zur anderen Elbseite mit Rettungswagen",
            "Fahrt KH Elbseite": "Verlegungstransport innerhalb des Klinikverbunds"
        }
        
        return descriptions.get(leistung, f"Medizinische Leistung: {leistung}")

class RechnungsdetailsModal(discord.ui.Modal, title='Rechnungsdetails eingeben'):
    def __init__(self, selected_services, total_price):
        super().__init__()
        self.selected_services = selected_services
        self.total_price = total_price
    
    empfaenger_discord = discord.ui.TextInput(
        label='Discord Name des Empfängers',
        placeholder='z.B. @username oder username#1234',
        required=True,
        max_length=100
    )
    
    empfaenger_ic = discord.ui.TextInput(
        label='IC Name des Empfängers',
        placeholder='Geben Sie den IC Namen des Empfängers ein...',
        required=True,
        max_length=100
    )
    
    aussteller_ic = discord.ui.TextInput(
        label='Ihr IC Name (Aussteller)',
        placeholder='Geben Sie Ihren IC Namen ein...',
        required=True,
        max_length=100
    )
    
    async def on_submit(self, interaction: discord.Interaction):
        # Versuche den Discord User zu finden
        empfaenger_user = None
        discord_input = self.empfaenger_discord.value.strip()
        
        # Entferne @ falls vorhanden
        if discord_input.startswith('@'):
            discord_input = discord_input[1:]
        
        # Suche nach dem User
        guild = interaction.guild
        
        # Versuche verschiedene Suchstrategien
        # 1. Nach User ID (falls Zahlen eingegeben wurden)
        if discord_input.isdigit():
            empfaenger_user = guild.get_member(int(discord_input))
        
        # 2. Nach exaktem Username
        if not empfaenger_user:
            for member in guild.members:
                if member.name.lower() == discord_input.lower():
                    empfaenger_user = member
                    break
        
        # 3. Nach Display Name
        if not empfaenger_user:
            for member in guild.members:
                if member.display_name and member.display_name.lower() == discord_input.lower():
                    empfaenger_user = member
                    break
        
        # 4. Nach Username#discriminator Format (falls noch verwendet)
        if not empfaenger_user and '#' in discord_input:
            username, discriminator = discord_input.split('#', 1)
            for member in guild.members:
                if member.name.lower() == username.lower() and member.discriminator == discriminator:
                    empfaenger_user = member
                    break
        
        # 5. Teilweise Übereinstimmung
        if not empfaenger_user:
            for member in guild.members:
                if discord_input.lower() in member.name.lower() or (member.display_name and discord_input.lower() in member.display_name.lower()):
                    empfaenger_user = member
                    break
        
        if not empfaenger_user:
            await interaction.response.send_message(
                f"❌ Benutzer '{self.empfaenger_discord.value}' nicht gefunden!\n"
                f"Versuchen Sie es mit:\n"
                f"• Exaktem Username: `username`\n"
                f"• Display Name: `Anzeigename`\n"
                f"• User ID: `123456789`\n"
                f"• Username mit Tag: `username#1234`",
                ephemeral=True
            )
            return
        
        # Erstelle "Rechnung erstellt" Embed
        embed = discord.Embed(
            title="Rechnung erstellt.",
            color=DISCORD_BLUE
        )
        embed.set_footer(text=f"©️ Städtisches Klinikum Hamburg {get_timestamp().strftime('%d.%m.%Y %H:%M')}")
        
        # Sende Rechnung in den Rechnungskanal
        rechnung_channel = bot.get_channel(RECHNUNG_CHANNEL_ID)
        if rechnung_channel:
            rechnung_message, website_url = await self.send_rechnung(
                rechnung_channel, 
                interaction.user, 
                empfaenger_user, 
                self.empfaenger_ic.value, 
                self.aussteller_ic.value
            )
            
            # Update Embed mit Link zur Rechnung
            if website_url:
                embed.description = f"Ihre Rechnung wurde [erstellt]({rechnung_message.jump_url}).\n\n🌐 **Website-Link:** {website_url}"
            else:
                embed.description = f"Ihre Rechnung wurde [erstellt]({rechnung_message.jump_url})."
            
            await interaction.response.send_message(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message("❌ Fehler: Rechnungskanal nicht gefunden!", ephemeral=True)
    
    async def send_rechnung(self, channel, aussteller, empfaenger, empfaenger_ic, aussteller_ic):
        # Erstelle Rechnungsinhalt
        leistungen_text = ""
        for service in self.selected_services:
            leistungen_text += f"• {service['leistung']} - {service['preis']}€\n"
        
        # Rechnung Embed
        embed = discord.Embed(
            title="Rechnung",
            description=f"""Sehr geehrte/r Patient/in,

hiermit erhalten Sie Ihre Rechnung zu Ihrem Aufenthalt bei uns im Städtischen Klinikum.
Bitte lesen Sie sich alles genau durch und begleichen Sie Ihre Rechnung schnellstmöglich. 
Eine vollständige Rechnung befindet sich im Thread unter dieser Nachricht.


**__Rechnungsinhalte:__**

**Empfänger:** {empfaenger_ic}
**Behandelnde Fachkraft:** {aussteller_ic}
**Behandlungsdatum:** {get_german_date()}
**Rechnungspreis:** {format_german_currency(self.total_price)} €


Die Gesamtsumme muss mit einem Beweis im unten erstellten Thread an unser Firmenkonto (<@{FIRMENKONTO_USER_ID}>) gesendet werden.
Sie haben sieben Tage Zeit die Rechnung zu bezahlen.
Wenn Sie dies bis dahin nicht getan haben, werden wir rechtliche Schritte gegen Sie einleiten.

Mit freundlichen Grüßen
{aussteller.mention}
~Finanzverwaltung des Klinikums
EHRN | Städtisches Klinikum Hamburg""",
            color=KLINIKUM_COLOR
        )
        embed.set_footer(text=f"©️ Städtisches Klinikum Hamburg {get_timestamp().strftime('%d.%m.%Y %H:%M')}")
        embed.set_image(url=BANNER_URL)
        
        # Sende Rechnung
        message_content = f"{empfaenger.mention}, Sie haben eine Rechnung erhalten."
        rechnung_message = await channel.send(content=message_content, embed=embed)
        
        # Erstelle Thread
        thread = await rechnung_message.create_thread(name="Rechnung")
        
        # Generiere PDF und lade auf Website hoch
        try:
            pdf_buffer, rechnungsnummer = await self.generate_pdf(empfaenger_ic, aussteller_ic)
            if pdf_buffer:
                # Importiere Upload-Funktion
                from server import upload_pdf_to_server
                
                # PDF auf Website hochladen
                rechnung_data = {
                    'empfaenger_ic': empfaenger_ic,
                    'aussteller_ic': aussteller_ic,
                    'total_price': self.total_price,
                    'services': self.selected_services,
                    'rechnungsnummer': rechnungsnummer,
                    'versicherungsart': 'Nicht angegeben',  # Fallback für alte Modal
                    'abteilung': 'Allgemeine Medizin',      # Fallback für alte Modal
                    'besonderheiten': '',                   # Fallback für alte Modal
                    'empfaenger_discord': empfaenger.display_name,
                    'aussteller_discord': aussteller.display_name,
                    'thread_id': str(thread.id)  # Thread-ID vom manuell erstellten Thread
                }
                
                website_url = upload_pdf_to_server(pdf_buffer, rechnung_data)
                
                if website_url:
                    # Sende schönes Zahlungsinfo-Embed in Thread
                    payment_embed = discord.Embed(
                        title="💳 Zahlungsinformationen",
                        description="Hier finden Sie alle wichtigen Informationen zur Begleichung Ihrer Rechnung.",
                        color=KLINIKUM_COLOR
                    )
                    
                    payment_embed.add_field(
                        name="💰 Rechnungsbetrag",
                        value=f"**{format_german_currency(self.total_price)} €**",
                        inline=True
                    )
                    
                    payment_embed.add_field(
                        name="📅 Zahlungsziel",
                        value=f"**{(datetime.datetime.now() + datetime.timedelta(days=7)).strftime('%d.%m.%Y')}**\n(7 Tage)",
                        inline=True
                    )
                    
                    payment_embed.add_field(
                        name="💰 Economy Zahlung",
                        value=f"**Betrag:** `{format_german_currency(self.total_price)}` €\n**Empfänger:** <@1381946657167507457>\n**Zahlungskanal:** [Economy](https://discord.com/channels/1129169956743946323/1298664537674747937)",
                        inline=False
                    )
                    
                    payment_embed.add_field(
                        name="📋 Zahlungsanweisungen",
                        value="**1.** `.with {betrag}` - Geld abheben\n**2.** `.pay {betrag} 1381946657167507457` - Zahlung senden\n\n💡 **Klicke auf das ℹ️ für detaillierte Anweisungen!**",
                        inline=False
                    )
                    
                    payment_embed.add_field(
                        name="🌐 Rechnung online ansehen",
                        value=f"[📄 Vollständige Rechnung anzeigen]({website_url})\n[⬇️ PDF herunterladen]({website_url}/pdf)",
                        inline=False
                    )
                    
                    payment_embed.add_field(
                        name="⚠️ Wichtige Hinweise",
                        value="• **Zahlungsfrist:** 7 Tage\n• **Bei Geldmangel:** `.work` oder `.collect` verwenden\n• **Alternative:** Für Firma/Fraktion arbeiten",
                        inline=False
                    )
                    
                    payment_embed.set_footer(
                        text=f"©️ Städtisches Klinikum Hamburg | Economy-System | {rechnungsnummer}"
                    )
                    
                    # Tutorial Button hinzufügen
                    class EconomyTutorialViewSimple(discord.ui.View):
                        def __init__(self, total_price):
                            super().__init__(timeout=None)
                            self.total_price = total_price
                        
                        @discord.ui.button(label="Tutorial", emoji="ℹ️", style=discord.ButtonStyle.primary, custom_id='economy_tutorial_simple')
                        async def tutorial_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                            tutorial_embed = discord.Embed(
                                title="💰 Economy Zahlungs-Tutorial",
                                description="**Schritt-für-Schritt Anleitung zur Zahlung:**",
                                color=KLINIKUM_COLOR
                            )
                            
                            tutorial_embed.add_field(
                                name="1️⃣ Geld abheben",
                                value=f"```\n.with {int(self.total_price):,}\n```\n📋 *Klicken zum Kopieren*",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="2️⃣ Zahlung senden",
                                value=f"```\n.pay {int(self.total_price):,} 1381946657167507457\n```\n📋 *Klicken zum Kopieren*",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="💡 Bei zu wenig Geld",
                                value="**Geld verdienen:**\n• `.work` - Arbeiten gehen\n• `.collect` - Tägliche Belohnung\n• Für Firma/Fraktion arbeiten",
                                inline=False
                            )
                            
                            tutorial_embed.add_field(
                                name="🔗 Economy Channel",
                                value="[💰 Zum Economy Channel](https://discord.com/channels/1129169956743946323/1298664537674747937)",
                                inline=False
                            )
                            
                            await interaction.response.send_message(embed=tutorial_embed, ephemeral=True)
                    
                    await thread.send(embed=payment_embed, view=EconomyTutorialViewSimple(self.total_price))
                    return rechnung_message, website_url
                else:
                    await thread.send("⚠️ Fehler beim Hochladen der Rechnung auf die Website.")
            else:
                await thread.send("⚠️ PDF-Rechnung konnte nicht generiert werden.")
        except Exception as e:
            print(f"Fehler beim PDF Upload: {e}")
            await thread.send("⚠️ Fehler beim Verarbeiten der Rechnung.")
        
        return rechnung_message, "http://localhost:8080"
    
    async def generate_pdf(self, empfaenger_ic, aussteller_ic):
        """Generiert eine KRASS professionelle und ausführliche PDF-Rechnung"""
        try:
            # Dateiname erstellen
            date_str = get_german_date().replace('.', '')
            rechnungsnummer = f"KH-HH-{datetime.datetime.now().strftime('%Y%m%d')}-{empfaenger_ic[:3].upper()}-{datetime.datetime.now().strftime('%H%M%S')}"
            filename = f"rechnung_{empfaenger_ic.lower().replace(' ', '_')}_{date_str}.pdf"
            
            # PDF in Memory erstellen mit erweiterten Margins
            buffer = io.BytesIO()
            doc = SimpleDocTemplate(
                buffer, 
                pagesize=A4,
                rightMargin=50,
                leftMargin=50,
                topMargin=80,
                bottomMargin=80
            )
            story = []
            
            # Erweiterte Styles
            styles = getSampleStyleSheet()
            
            # Custom Styles erstellen
            from reportlab.lib.styles import ParagraphStyle
            from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
            
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=24,
                spaceAfter=30,
                alignment=TA_CENTER,
                textColor=colors.HexColor('#f2c50f'),
                fontName='Helvetica-Bold'
            )
            
            header_style = ParagraphStyle(
                'CustomHeader',
                parent=styles['Heading2'],
                fontSize=14,
                spaceAfter=12,
                spaceBefore=20,
                textColor=colors.HexColor('#2c3e50'),
                fontName='Helvetica-Bold'
            )
            
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=10,
                spaceAfter=6,
                alignment=TA_JUSTIFY,
                fontName='Helvetica'
            )
            
            small_style = ParagraphStyle(
                'SmallText',
                parent=styles['Normal'],
                fontSize=8,
                textColor=colors.grey,
                fontName='Helvetica'
            )
            
            # === HEADER SECTION ===
            # Logo und Klinikum Header
            header_data = []
            
            # Logo hinzufügen (falls vorhanden)
            logo_path = "KlinikumHamburg.png"
            if os.path.exists(logo_path):
                logo = Image(logo_path, width=120, height=60)
                klinikum_header = Paragraph("""
                <b><font size="16" color="#f2c50f">STÄDTISCHES KLINIKUM HAMBURG</font></b><br/>
                <font size="12" color="#2c3e50">Exzellenz in der Medizin seit 2024</font><br/>
                <font size="10">EHRN | Finanzverwaltung</font><br/>
                <font size="9">Groß-Sand 1 | 20246 Hamburg | Deutschland</font><br/>
                <font size="9">E-Mail: finanzen@klinikumhamburg.de</font><br/>
                <font size="9">Web: www.klinikumhamburg.de</font>
                """, normal_style)
                
                header_table = Table([[logo, klinikum_header]], colWidths=[140, 350])
                header_table.setStyle(TableStyle([
                    ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                    ('ALIGN', (0, 0), (0, 0), 'LEFT'),
                    ('ALIGN', (1, 0), (1, 0), 'RIGHT'),
                ]))
                story.append(header_table)
            else:
                # Fallback ohne Logo
                klinikum_header = Paragraph("""
                <b><font size="18" color="#f2c50f">STÄDTISCHES KLINIKUM HAMBURG</font></b><br/>
                <font size="12" color="#2c3e50">Exzellenz in der Medizin seit 2024</font><br/>
                EHRN | Finanzverwaltung<br/>
                Groß-Sand 1 | 20246 Hamburg | Deutschland<br/>
E-Mail: finanzen@klinikumhamburg.de
                """, normal_style)
                story.append(klinikum_header)
            
            story.append(Spacer(1, 30))
            
            # === RECHNUNG TITEL ===
            title = Paragraph("RECHNUNG", title_style)
            story.append(title)
            story.append(Spacer(1, 20))
            
            # === RECHNUNGSDETAILS SECTION ===
            current_time = datetime.datetime.now()
            zahlungsziel = current_time + datetime.timedelta(days=7)
            
            # Aufenthaltsdauer berechnen
            entlassungstag = current_time
            aufnahmetag = current_time - datetime.timedelta(days=aufenthalt_tage-1)
            
            # Zwei-Spalten Layout für Rechnungsdetails
            left_details = Paragraph(f"""
            <b>Rechnungsnummer:</b><br/>
            <font color="#f2c50f">{rechnungsnummer}</font><br/><br/>
            
            <b>Rechnungsdatum:</b><br/>
            {get_german_date()}<br/><br/>
            
            <b>Behandlungsdatum:</b><br/>
            {get_german_date()}<br/><br/>
            
            <b>Zahlungsziel:</b><br/>
            <font color="red">{zahlungsziel.strftime('%d.%m.%Y')}</font><br/><br/>
            
            <b>Steuer-Nr.:</b><br/>
            DE123456789<br/><br/>
            
            <b>Umsatzsteuer-ID:</b><br/>
            DE987654321
            """, normal_style)
            
            right_details = Paragraph(f"""
            <b>Patient/in:</b><br/>
            <font size="12"><b>{empfaenger_ic}</b></font><br/><br/>
            
            <b>Behandelnde Fachkraft:</b><br/>
            <font size="12"><b>{aussteller_ic}</b></font><br/><br/>
            
            <b>Abteilung:</b><br/>
            {abteilung}<br/><br/>
            
            <b>Versicherungsart:</b><br/>
            {versicherungsart}<br/><br/>
            
            <b>Aufenthaltsdauer:</b><br/>
            {aufnahmetag.strftime('%d.%m.%Y')} - {entlassungstag.strftime('%d.%m.%Y')} ({aufenthalt_tage} Tag{'e' if aufenthalt_tage != 1 else ''})<br/><br/>
            
            <b>Entlassungsgrund:</b><br/>
            Behandlung abgeschlossen
            """, normal_style)
            
            details_table = Table([[left_details, right_details]], colWidths=[250, 250])
            details_table.setStyle(TableStyle([
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
                ('BACKGROUND', (0, 0), (-1, -1), colors.HexColor('#f8f9fa')),
                ('BOX', (0, 0), (-1, -1), 1, colors.HexColor('#dee2e6')),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#dee2e6')),
                ('LEFTPADDING', (0, 0), (-1, -1), 12),
                ('RIGHTPADDING', (0, 0), (-1, -1), 12),
                ('TOPPADDING', (0, 0), (-1, -1), 12),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
            ]))
            story.append(details_table)
            story.append(Spacer(1, 30))
            
            # === LEISTUNGEN SECTION ===
            story.append(Paragraph("ERBRACHTE LEISTUNGEN", header_style))
            story.append(Spacer(1, 15))
            
            # Detaillierte Leistungstabelle
            leistungen_data = [
                ['Pos.', 'Datum', 'Leistungsart', 'Beschreibung', 'Anzahl', 'Einzelpreis', 'MwSt.', 'Gesamtpreis']
            ]
            
            pos = 1
            subtotal = 0
            mwst_gesamt = 0
            
            for service in self.selected_services:
                einzelpreis = service['preis']
                mwst_satz = 19  # 19% MwSt
                mwst_betrag = round(einzelpreis * mwst_satz / 119, 2)  # MwSt aus Bruttopreis
                netto_preis = einzelpreis - mwst_betrag
                
                # Detaillierte Beschreibung basierend auf Kategorie
                beschreibung = self.get_service_description(service['leistung'], service['kategorie'])
                
                leistungen_data.append([
                    f"{pos:02d}",
                    get_german_date(),
                    service['kategorie'],
                    beschreibung,
                    "1x",
                    f"{format_german_currency(netto_preis)} €",
                    f"{mwst_satz}%",
                    f"{format_german_currency(einzelpreis)} €"
                ])
                
                subtotal += netto_preis
                mwst_gesamt += mwst_betrag
                pos += 1
            
            # Zwischensummen
            leistungen_data.append(['', '', '', '', '', '', 'Zwischensumme:', f"{format_german_currency(subtotal)} €"])
            leistungen_data.append(['', '', '', '', '', '', 'MwSt. (19%):', f"{format_german_currency(mwst_gesamt)} €"])
            leistungen_data.append(['', '', '', '', '', '', 'GESAMTSUMME:', f"{format_german_currency(self.total_price)} €"])
            
            leistungen_table = Table(leistungen_data, colWidths=[20, 50, 70, 180, 30, 55, 45, 70])
            leistungen_table.setStyle(TableStyle([
                # Header
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                
                # Datenzeilen
                ('BACKGROUND', (0, 1), (-1, -4), colors.white),
                ('ALIGN', (0, 1), (-1, -1), 'CENTER'),
                ('ALIGN', (3, 1), (3, -4), 'LEFT'),  # Beschreibung linksbündig
                ('FONTNAME', (0, 1), (-1, -4), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -4), 8),
                
                # Summenzeilen
                ('BACKGROUND', (0, -3), (-1, -1), colors.HexColor('#f8f9fa')),
                ('FONTNAME', (0, -3), (-1, -1), 'Helvetica-Bold'),
                ('FONTSIZE', (0, -3), (-1, -1), 9),
                ('ALIGN', (6, -3), (6, -1), 'RIGHT'),
                ('ALIGN', (7, -3), (7, -1), 'RIGHT'),
                
                # Gesamtsumme hervorheben
                ('BACKGROUND', (0, -1), (-1, -1), colors.HexColor('#f2c50f')),
                ('TEXTCOLOR', (0, -1), (-1, -1), colors.black),
                ('FONTSIZE', (0, -1), (-1, -1), 10),
                
                # Rahmen
                ('GRID', (0, 0), (-1, -1), 0.5, colors.black),
                ('BOX', (0, 0), (-1, -1), 1, colors.black),
                
                # Padding
                ('TOPPADDING', (0, 0), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
                ('LEFTPADDING', (0, 0), (-1, -1), 6),
                ('RIGHTPADDING', (0, 0), (-1, -1), 6),
            ]))
            story.append(leistungen_table)
            story.append(Spacer(1, 30))
            
            # === ZAHLUNGSINFORMATIONEN ===
            story.append(Paragraph("ZAHLUNGSINFORMATIONEN", header_style))
            
            payment_info = Paragraph(f"""
            <b>Zahlungsbetrag:</b> <font size="14" color="#f2c50f"><b>{format_german_currency(self.total_price)} €</b></font><br/>
            <b>Zahlungsziel:</b> <font color="red">{zahlungsziel.strftime('%d.%m.%Y')} (7 Tage)</font><br/><br/>
            
            <b>Economy-Zahlung:</b><br/>
            Empfänger: Klinikum Hamburg (ID: 1381946657167507457)<br/>
            Discord Economy Channel: #economy<br/>
            Server: Klinikum Hamburg Discord<br/><br/>
            
            <b>Zahlungsanweisungen:</b><br/>
            1. <font face="Courier"><b>.with {int(self.total_price):,}</b></font> - Geld abheben<br/>
            2. <font face="Courier"><b>.pay {int(self.total_price):,} 1381946657167507457</b></font> - Zahlung senden<br/><br/>
            
            <b>Bei zu wenig Geld:</b><br/>
            • <font face="Courier">.work</font> - Arbeiten gehen<br/>
            • <font face="Courier">.collect</font> - Tägliche Belohnung<br/>
            • Für Firma/Fraktion arbeiten<br/><br/>
            
            <b>Wichtige Hinweise:</b><br/>
            • Zahlung erfolgt über das Discord Economy-System<br/>
            • Bei Fragen zur Rechnung wenden Sie sich an unsere Finanzverwaltung<br/>
            • Diese Rechnung wurde maschinell erstellt und ist ohne Unterschrift gültig<br/>
            • Bei Zahlungsverzug werden Mahngebühren und Verzugszinsen erhoben<br/>
            • Nach Ablauf des Zahlungsziels behalten wir uns rechtliche Schritte vor
            """, normal_style)
            story.append(payment_info)
            story.append(Spacer(1, 30))
            
            # === RECHTLICHE HINWEISE ===
            story.append(Paragraph("RECHTLICHE HINWEISE", header_style))
            
            legal_info = Paragraph("""
            <b>Datenschutz:</b> Ihre Daten werden gemäß DSGVO verarbeitet und nicht an Dritte weitergegeben.<br/>
            <b>Widerspruchsrecht:</b> Sie haben das Recht, binnen 14 Tagen gegen diese Rechnung Widerspruch einzulegen.<br/>
            <b>Gerichtsstand:</b> Für alle Streitigkeiten ist das Amtsgericht Hamburg zuständig.<br/>
            <b>Salvatorische Klausel:</b> Sollten einzelne Bestimmungen unwirksam sein, bleibt der Rest gültig.<br/>
            <b>Aufbewahrungspflicht:</b> Diese Rechnung ist 10 Jahre aufzubewahren (§ 147 AO).
            """, small_style)
            story.append(legal_info)
            story.append(Spacer(1, 40))
            
            # === FOOTER ===
            footer_text = Paragraph(f"""
            <b>Mit freundlichen Grüßen</b><br/>
            Finanzverwaltung des Städtischen Klinikums Hamburg<br/>
            EHRN | Städtisches Klinikum Hamburg<br/><br/>
            
            <font size="8" color="grey">
            Geschäftsführung: Prof. Dr. med. Lower Schaf, Prof. Dr. med. Jonas Schaf<br/>
            Handelsregister: HRB 123456 Hamburg | Steuernummer: 17/123/45678<br/>
            Umsatzsteuer-ID: DE987654321 | Gläubiger-ID: DE98ZZZ00000123456<br/>
            Erstellt am: {current_time.strftime('%d.%m.%Y um %H:%M:%S')} | Seite 1 von 1
            <br/>
            <br/>
            Hinweis: Alle Angaben sind fiktiv.
            </font>
            """, normal_style)
            story.append(footer_text)
            
            # PDF erstellen
            doc.build(story)
            buffer.seek(0)
            
            # Buffer und Rechnungsnummer zurückgeben
            return buffer, rechnungsnummer
            
        except Exception as e:
            print(f"Fehler beim PDF erstellen: {e}")
            return None, None
    
    def get_service_description(self, leistung, kategorie):
        """Gibt detaillierte Beschreibungen für Leistungen zurück"""
        descriptions = {
            # Stationäre Leistungen
            "Allgemeine Pflege": "Umfassende pflegerische Betreuung inkl. Grundpflege, Medikamentengabe und Überwachung",
            "Stationärer Aufenthalt": "Unterbringung im Mehrbettzimmer inkl. Verpflegung und Reinigung",
            
            # Ärztliche Leistungen
            "Aufnahmeuntersuchung": "Ausführliche Anamnese, körperliche Untersuchung und Behandlungsplanung",
            
            # Operationen
            "Chirurgischer Eingriff Klein": "Kleinere operative Maßnahme unter Lokalanästhesie",
            "Chirurgischer Eingriff Groß": "Umfangreiche Operation unter Vollnarkose mit Nachbetreuung",
            "OP-Materialien": "Sterile Instrumente, Nahtmaterial und Implantate",
            "Schienen": "Orthopädische Schienen zur Ruhigstellung und Heilungsförderung",
            
            # Diagnostik
            "Ultraschall": "Sonographische Untersuchung zur Organdarstellung",
            "Röntgen": "Radiologische Aufnahme zur Knochen- und Organdiagnostik",
            "CT": "Computertomographische Schnittbildgebung",
            "MRT": "Magnetresonanztomographie für detaillierte Weichteildarstellung",
            "EKG/Monitoring": "Elektrokardiogramm und kontinuierliche Herzüberwachung",
            
            # Medikamente
            "Medikamente": "Verschreibungspflichtige Arzneimittel nach ärztlicher Verordnung",
            "Infusionen": "Intravenöse Flüssigkeitsgabe und Elektrolytausgleich",
            "Bluttransfusionen": "Transfusion von Blutprodukten nach strenger Indikation",
            "Salben": "Topische Medikamente zur äußerlichen Anwendung",
            
            # Materialien
            "Verbandmaterial": "Sterile Wundauflagen, Kompressen und Fixiermaterial",
            "Zugang": "Venöser oder arterieller Gefäßzugang für Therapie",
            "Katheter": "Harnkatheter oder zentralvenöser Katheter",
            "Gehhilfen": "Krücken, Gehstützen oder Rollator zur Mobilisation",
            "Rollstuhl": "Rollstuhl für Transport und Mobilität",
            
            # Fahrdienst
            "Fahrt andere Elbseite": "Krankentransport zur anderen Elbseite mit Rettungswagen",
            "Fahrt KH Elbseite": "Verlegungstransport innerhalb des Klinikverbunds"
        }
        
        return descriptions.get(leistung, f"Medizinische Leistung: {leistung}")


# Bot starten
if __name__ == "__main__":
    # E-Mail Test Command (nur für Admins)
    @bot.command(name='emailtest')
    async def email_test(ctx):
        """Testet das E-Mail System (nur für Admins)"""
        if not ctx.author.guild_permissions.administrator:
            await ctx.send("❌ Nur Administratoren können diesen Befehl verwenden.", ephemeral=True)
            return
        
        try:
            from email_monitor import EmailMonitor
            
            # Teste E-Mail Verbindung
            embed = discord.Embed(
                title="📧 E-Mail System Test",
                description="Teste die Verbindung zum E-Mail Server...",
                color=KLINIKUM_COLOR
            )
            
            test_message = await ctx.send(embed=embed)
            
            # Simuliere E-Mail Check
            import imaplib
            from email_monitor import EMAIL_CONFIG
            
            mail = imaplib.IMAP4_SSL(EMAIL_CONFIG['IMAP_SERVER'], EMAIL_CONFIG['IMAP_PORT'])
            mail.login(EMAIL_CONFIG['EMAIL'], EMAIL_CONFIG['PASSWORD'])
            mail.select('INBOX')
            
            # Zähle E-Mails
            status, messages = mail.search(None, 'ALL')
            total_emails = len(messages[0].split()) if messages[0] else 0
            
            status, unread = mail.search(None, 'UNSEEN')
            unread_emails = len(unread[0].split()) if unread[0] else 0
            
            mail.close()
            mail.logout()
            
            # Update Embed
            embed.color = 0x00ff00  # Grün
            embed.description = "✅ E-Mail Verbindung erfolgreich!"
            embed.add_field(name="📊 Statistiken", value=f"**Gesamt:** {total_emails} E-Mails\n**Ungelesen:** {unread_emails} E-Mails", inline=False)
            embed.add_field(name="📧 Konfiguration", value=f"**Server:** {EMAIL_CONFIG['IMAP_SERVER']}\n**E-Mail:** {EMAIL_CONFIG['EMAIL']}", inline=False)
            
            await test_message.edit(embed=embed)
            
        except Exception as e:
            embed.color = 0xff0000  # Rot
            embed.description = f"❌ E-Mail Test fehlgeschlagen: {str(e)}"
            await test_message.edit(embed=embed)

    bot.run(os.getenv('BOT_TOKEN'))
