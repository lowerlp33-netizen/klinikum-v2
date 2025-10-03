import os
import json
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, jsonify, send_file, flash
from flask_session import Session
import requests
from io import BytesIO
import sqlite3
from config import BOT_TOKEN, DISCORD_GUILD_ID, DISCORD_ADMIN_ROLE_ID, DISCORD_CLIENT_ID, DISCORD_CLIENT_SECRET, RECHNUNG_CHANNEL_ID
from datetime import datetime
import requests
import json
import discord
from discord.ext import commands
from discord import Intents
import os

# Globale Bot-Instanz für Team-Seite
team_bot = None

# Globale Bot-Instanz für Kontaktformular
contact_bot = None

import uuid
import requests
from functools import wraps

def format_german_currency(amount):
    """Formatiert Beträge im deutschen Format ohne unnötige dezimalstellen"""
    if isinstance(amount, (int, float)):
        # Prüfe ob es eine ganze Zahl ist
        if amount == int(amount):
            # Ganze Zahl - formatiere mit Tausendertrennzeichen
            return f"{int(amount):,}".replace(",", ".") + " €"
        else:
            # Dezimalzahl - formatiere mit 2 Nachkommastellen
            return f"{amount:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".") + " €"

def get_discord_avatar_url(user_id, avatar_hash):
    """Erstellt die korrekte Discord-Avatar-URL"""
    if not avatar_hash:
        # Fallback: Standard-Avatar basierend auf Discriminator
        default_avatar = int(user_id) % 5
        return f"https://cdn.discordapp.com/embed/avatars/{default_avatar}.png"
    
    # Prüfe ob animierter Avatar (beginnt mit 'a_')
    if avatar_hash.startswith('a_'):
        return f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.gif"
    else:
        return f"https://cdn.discordapp.com/avatars/{user_id}/{avatar_hash}.png"

# Fallback für fehlende Konfiguration
try:
    from config import FLASK_SECRET_KEY
except ImportError:
    FLASK_SECRET_KEY = 'fallback_secret_key_change_in_production'
    FLASK_SECRET_KEY = 'fallback_secret_key'

app = Flask(__name__)
app.secret_key = FLASK_SECRET_KEY or 'fallback_secret_key_change_in_production'

# Deutsche Zahlenformatierung
def format_currency(value):
    """Formatiert Zahlen im deutschen Format: 2.000 € (ohne Nachkommastellen bei ganzen Zahlen)"""
    try:
        if value is None:
            return "0 €"
        # Konvertiere zu float falls String
        if isinstance(value, str):
            value = float(value)
        
        # Prüfe ob es eine ganze Zahl ist
        if value == int(value):
            # Ganze Zahl - formatiere ohne Nachkommastellen
            formatted = f"{int(value):,}".replace(',', '.')
            return f"{formatted} €"
        else:
            # Dezimalzahl - formatiere mit 2 Nachkommastellen
            formatted = f"{value:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.')
            return f"{formatted} €"
    except (ValueError, TypeError):
        return "0 €"

# Registriere Filter für Templates
app.jinja_env.filters['currency'] = format_currency

# Discord OAuth2 Konfiguration (aus .env)
DISCORD_CONFIG = {
    'CLIENT_ID': DISCORD_CLIENT_ID,
    'CLIENT_SECRET': DISCORD_CLIENT_SECRET,
    'BOT_TOKEN': BOT_TOKEN,  # Für sichere API-Calls
    'REDIRECT_URI': 'http://localhost:8080/auth/callback',
    'SCOPE': 'identify guilds',
    'DISCORD_GUILD_ID': DISCORD_GUILD_ID,
    'ADMIN_ROLE_ID': DISCORD_ADMIN_ROLE_ID
}

# Template Filter hinzufügen
@app.template_filter('currency')
def currency_filter(amount):
    return format_german_currency(amount)

# Verzeichnisse erstellen
os.makedirs('static/pdfs', exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('templates', exist_ok=True)
os.makedirs('data', exist_ok=True)

# Rechnungen Datenbank (JSON)
RECHNUNGEN_DB = 'data/rechnungen.json'

def load_rechnungen():
    """Lädt alle Rechnungen aus der JSON-Datei"""
    if os.path.exists(RECHNUNGEN_DB):
        try:
            with open(RECHNUNGEN_DB, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            print(f"Fehler beim Laden der Rechnungen: {e}")
            return {}
    return {}

def save_rechnungen_OLD(data):
    """ALTE Funktion - Speichert Rechnungen in JSON Datei (DEPRECATED)"""
    with open(RECHNUNGEN_DB, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

# Discord OAuth2 Hilfsfunktionen
def get_discord_user_info(access_token):
    """Holt Discord Benutzerinformationen"""
    headers = {'Authorization': f'Bearer {access_token}'}
    response = requests.get('https://discord.com/api/users/@me', headers=headers)
    if response.status_code == 200:
        return response.json()
    return None

def get_discord_user_guilds(access_token):
    """Holt Discord Server-Mitgliedschaften"""
    headers = {'Authorization': f'Bearer {access_token}'}
    response = requests.get('https://discord.com/api/users/@me/guilds', headers=headers)
    if response.status_code == 200:
        return response.json()
    return []

def get_discord_guild_member(guild_id, user_id, bot_token):
    """Holt Discord Server-Mitglied Details mit Rollen (SICHER mit Bot-Token)"""
    headers = {'Authorization': f'Bot {bot_token}'}
    
    try:
        # Hole Mitglied-Details vom Server mit Bot-Token (SICHER!)
        response = requests.get(
            f'https://discord.com/api/guilds/{guild_id}/members/{user_id}',
            headers=headers
        )
        
        if response.status_code == 200:
            member_data = response.json()
            return {
                'user': member_data.get('user', {}),
                'roles': member_data.get('roles', []),
                'joined_at': member_data.get('joined_at'),
                'nick': member_data.get('nick')
            }
        elif response.status_code == 404:
            # Benutzer ist nicht Mitglied des Servers
            return None
        else:
            print(f"Discord API Fehler: {response.status_code} - {response.text}")
            return None
            
    except Exception as e:
        print(f"Fehler beim Discord API Call: {e}")
        return None

def get_category_priority(category):
    """Gibt die Priorität einer Kategorie zurück"""
    category_priorities = {
        'Geschäftsführung': 1,
        'Leitung': 2,
        'Ärzte': 3,
        'Fachkräfte': 4
    }
    return category_priorities.get(category, 999)

def calculate_team_stats(team_members):
    """Berechnet dynamische Statistiken basierend auf Team-Mitgliedern"""
    stats = {
        'total_members': 0,
        'doctors': 0,
        'leadership': 0,
        'nurses': 0
    }
    
    for team_section in team_members:
        category = team_section.get('category', '')
        member_count = len(team_section.get('members', []))
        
        stats['total_members'] += member_count
        
        if category == 'Ärzte':
            stats['doctors'] = member_count
        elif category == 'Leitung':
            stats['leadership'] = member_count
        elif category == 'Fachkräfte':
            stats['nurses'] = member_count
    
    return stats

def get_team_members():
    """Holt alle Team-Mitglieder aus Discord sortiert nach Rollen"""
    try:
        # Rollen-Hierarchie nach Priorität (höchste zuerst)
        role_hierarchy = {
            # Geschäftsführung
            1264667591541133333: {'priority': 1, 'category': 'Geschäftsführung', 'color': '#FFD700', 'icon': 'fas fa-crown'},
            1380904937571225600: {'priority': 2, 'category': 'Geschäftsführung', 'color': '#FFD700', 'icon': 'fas fa-crown'},
            
            # Leitung
            1257455176239808523: {'priority': 3, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            1381001994147467405: {'priority': 4, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            1381004140666159204: {'priority': 5, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            1381006128829300896: {'priority': 6, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            1381227973881102378: {'priority': 7, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            1380946862806405332: {'priority': 8, 'category': 'Leitung', 'color': '#FF6B6B', 'icon': 'fas fa-user-tie'},
            
            # Ärzte
            1236076758177026219: {'priority': 9, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            1381002956505350237: {'priority': 10, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            1236079249862168586: {'priority': 11, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            1345534252321738923: {'priority': 12, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            1236079320682987683: {'priority': 13, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            1236079423401230388: {'priority': 14, 'category': 'Ärzte', 'color': '#4ECDC4', 'icon': 'fas fa-user-md'},
            
            # Fachkräfte
            1369705553105780866: {'priority': 15, 'category': 'Fachkräfte', 'color': '#45B7D1', 'icon': 'fas fa-user-nurse'},
            1369705400374395050: {'priority': 16, 'category': 'Fachkräfte', 'color': '#45B7D1', 'icon': 'fas fa-user-nurse'},
            1311255463530074122: {'priority': 17, 'category': 'Fachkräfte', 'color': '#45B7D1', 'icon': 'fas fa-user-nurse'},
            1236091573578498048: {'priority': 18, 'category': 'Fachkräfte', 'color': '#45B7D1', 'icon': 'fas fa-user-nurse'},
            1236091826792960010: {'priority': 19, 'category': 'Fachkräfte', 'color': '#45B7D1', 'icon': 'fas fa-user-nurse'}
        }
        
        # Individuelle Beschreibungen für Geschäftsführung
        gf_descriptions = {
            'Prof. Dr. med. Lower Schaf': {
                'description': 'Als erfahrener Kardiologe und Visionär führt Prof. Schaf das Klinikum mit innovativen Ansätzen in die Zukunft der Medizin.',
                'specialties': ['Kardiologie', 'Führung', 'Innovation'],
                'achievements': [
                    {'icon': 'fas fa-award', 'text': '25+ Jahre Erfahrung', 'color': 'text-warning'},
                    {'icon': 'fas fa-graduation-cap', 'text': 'Harvard Medical School', 'color': 'text-info'},
                    {'icon': 'fas fa-heart', 'text': 'Spezialist für Herzchirurgie', 'color': 'text-danger'}
                ],
                'email': 'lower.schaf@klinikumhamburg.de'
            },
            'Prof. Dr. med. Jonas Schaf': {
                'description': 'Prof. Jonas Schaf bringt modernste Technologien und Forschungsansätze in die tägliche Patientenversorgung ein.',
                'specialties': ['Neurologie', 'Forschung', 'Technologie'],
                'achievements': [
                    {'icon': 'fas fa-microscope', 'text': 'Forschungsleiter', 'color': 'text-success'},
                    {'icon': 'fas fa-brain', 'text': 'Neurologie-Experte', 'color': 'text-purple'},
                    {'icon': 'fas fa-robot', 'text': 'KI in der Medizin', 'color': 'text-primary'}
                ],
                'email': 'jonas.schaf@klinikumhamburg.de'
            }
        }
        
        # Verwende Discord API direkt
        print("🔍 Verwende Discord API für Team-Daten...")
        headers = {'Authorization': f'Bot {BOT_TOKEN}'}
        
        # Hole zuerst alle Rollen vom Server
        try:
            roles_response = requests.get(
                f'https://discord.com/api/guilds/{DISCORD_GUILD_ID}/roles',
                headers=headers
            )
            
            if roles_response.status_code != 200:
                print(f"❌ Discord Rollen API Fehler: {roles_response.status_code}")
                return []
            
            guild_roles = {int(role['id']): role['name'] for role in roles_response.json()}
            print(f"ℹ️  {len(guild_roles)} Rollen vom Server erhalten")
        except Exception as e:
            print(f"❌ Fehler beim Laden der Rollen: {e}")
            return []
        
        try:
            # Hole alle Guild-Mitglieder
            response = requests.get(
                f'https://discord.com/api/guilds/{DISCORD_GUILD_ID}/members?limit=1000',
                headers=headers
            )
            
            if response.status_code != 200:
                print(f"❌ Discord API Fehler: {response.status_code} - {response.text}")
                return []
            
            members = response.json()
            print(f"ℹ️  {len(members)} Mitglieder von Discord API erhalten")
            
            team_data = {}
            processed_users = set()  # Verhindert Duplikate
            
            # Verarbeite jeden Member
            for member_data in members:
                user = member_data.get('user', {})
                user_id = user.get('id')
                
                if user.get('bot', False):  # Überspringe Bots
                    continue
                    
                if user_id in processed_users:  # Überspringe bereits verarbeitete User
                    continue
                
                # Hole Rollen-IDs
                member_role_ids = [int(role_id) for role_id in member_data.get('roles', [])]
                
                # Finde höchste Rolle (niedrigste Prioritätszahl)
                highest_role_id = None
                highest_priority = 999
                
                for role_id in member_role_ids:
                    if role_id in role_hierarchy:
                        role_data = role_hierarchy[role_id]
                        if role_data['priority'] < highest_priority:
                            highest_priority = role_data['priority']
                            highest_role_id = role_id
                
                if highest_role_id:
                    role_info = role_hierarchy[highest_role_id]
                    role_name = guild_roles.get(highest_role_id, 'Unbekannte Rolle')
                    category = role_info['category']
                    
                    # Erstelle Avatar-URL
                    avatar_url = None
                    if user.get('avatar'):
                        avatar_url = f"https://cdn.discordapp.com/avatars/{user['id']}/{user['avatar']}.png?size=256"
                    else:
                        # Default Discord Avatar
                        discriminator = int(user.get('discriminator', '0'))
                        avatar_url = f"https://cdn.discordapp.com/embed/avatars/{discriminator % 5}.png"
                    
                    # Name: Nickname falls vorhanden, sonst Username
                    display_name = member_data.get('nick') or user.get('global_name') or user.get('username', 'Unbekannt')
                    
                    # Erstelle Member-Daten
                    processed_member = {
                        'id': user.get('id'),
                        'name': display_name,
                        'username': user.get('username', 'Unbekannt'),
                        'avatar_url': avatar_url,
                        'role': role_name,  # Echter Discord-Rollenname
                        'category': category,  # Kategorie für Gruppierung
                        'role_color': role_info['color'],
                        'role_icon': role_info['icon'],
                        'priority': role_info['priority'],
                        'joined_at': member_data.get('joined_at', '').split('T')[0] if member_data.get('joined_at') else 'Unbekannt'
                    }
                    
                    # Füge Beschreibung hinzu (nur für GF)
                    if category == 'Geschäftsführung' and display_name in gf_descriptions:
                        gf_data = gf_descriptions[display_name]
                        processed_member.update({
                            'description': gf_data['description'],
                            'specialties': gf_data['specialties'],
                            'achievements': gf_data['achievements'],
                            'email': gf_data['email']
                        })
                    
                    # Gruppiere nach Priorität (für Sortierung)
                    priority_key = role_info['priority']
                    if priority_key not in team_data:
                        team_data[priority_key] = {
                            'members': [],
                            'role_name': role_name,
                            'category': category,
                            'role_info': role_info
                        }
                    team_data[priority_key]['members'].append(processed_member)
                    processed_users.add(user_id)  # Markiere User als verarbeitet
                    
                    print(f"✅ Mitglied hinzugefügt: {display_name} ({role_name}) - Höchste Rolle")
                else:
                    username = user.get('username', 'Unbekannt')
                    print(f"⚠️  {username} hat keine relevante Rolle (Rollen: {member_role_ids})")
            
            # Gruppiere nach Kategorien
            category_data = {}
            
            # Sammle alle Members nach Kategorien
            for priority_data in team_data.values():
                category = priority_data['category']
                if category not in category_data:
                    category_data[category] = {
                        'members': [],
                        'category_priority': get_category_priority(category),
                        'role_info': priority_data['role_info']  # Verwende Info der ersten Rolle in Kategorie
                    }
                
                # Füge alle Members dieser Priorität zur Kategorie hinzu
                category_data[category]['members'].extend(priority_data['members'])
            
            # Sortiere Members innerhalb jeder Kategorie nach Priorität, dann alphabetisch
            for category_info in category_data.values():
                category_info['members'].sort(key=lambda x: (x['priority'], x['name']))
            
            # Sortiere Kategorien nach Priorität und gib zurück
            sorted_team = []
            for category in sorted(category_data.keys(), key=lambda x: get_category_priority(x)):
                category_info = category_data[category]
                sorted_team.append({
                    'role_name': category,  # Kategorie-Name als Titel
                    'category': category,
                    'role_info': category_info['role_info'],
                    'members': category_info['members']
                })
            
            print(f"ℹ️  Insgesamt {len(sorted_team)} Rollen-Gruppen gefunden")
            return sorted_team
            
        except ImportError as e:
            print(f"❌ Bot-Import Fehler: {e}")
            return []
        except Exception as e:
            print(f"❌ Bot-Zugriff Fehler: {e}")
            return []
        
    except Exception as e:
        print(f"Fehler beim Laden der Team-Mitglieder: {e}")
        return []

def check_user_admin_role(user_roles, admin_role_id):
    """Prüft ob Benutzer Admin-Rolle hat (SICHER)"""
    return admin_role_id in user_roles

def get_user_permissions(guild_id, user_id, bot_token, admin_role_id):
    """Holt vollständige Benutzer-Berechtigungen (SICHERSTE METHODE)"""
    member_data = get_discord_guild_member(guild_id, user_id, bot_token)
    
    if not member_data:
        return {
            'is_member': False,
            'is_admin': False,
            'roles': [],
            'display_name': None
        }
    
    user_roles = member_data.get('roles', [])
    is_admin = check_user_admin_role(user_roles, admin_role_id)
    display_name = member_data.get('nick') or member_data.get('user', {}).get('username', 'Unknown')
    
    return {
        'is_member': True,
        'is_admin': is_admin,
        'roles': user_roles,
        'display_name': display_name,
        'joined_at': member_data.get('joined_at')
    }

def login_required(f):
    """Decorator für Login-Pflicht"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'discord_user' not in session:
            return redirect(url_for('discord_login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    """Decorator für Admin-Berechtigung (SICHER mit echten Rollen)"""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'discord_user' not in session:
            return redirect(url_for('discord_login'))
        
        user = session['discord_user']
        
        # ECHTE Admin-Prüfung mit Discord-Rollen
        if not user.get('is_admin', False):
            return render_template('error.html', 
                message="Administratoren-Berechtigung erforderlich!"), 403
        
        return f(*args, **kwargs)
    return decorated_function

def refresh_user_permissions(user_id):
    """Aktualisiert Benutzer-Berechtigungen (für Session-Refresh)"""
    if 'discord_user' not in session:
        return False
    
    permissions = get_user_permissions(
        DISCORD_CONFIG['DISCORD_GUILD_ID'],
        user_id,
        DISCORD_CONFIG['BOT_TOKEN'],
        DISCORD_CONFIG['ADMIN_ROLE_ID']
    )
    
    if permissions['is_member']:
        # Update Session mit aktuellen Berechtigungen
        session['discord_user'].update({
            'is_admin': permissions['is_admin'],
            'roles': permissions['roles'],
            'display_name': permissions['display_name']
        })
        return True
    
    return False

def upload_pdf_to_server(pdf_buffer, rechnung_data):
    """Lädt PDF auf Server hoch und gibt URL zurück (NUR FÜR BOT-RECHNUNGEN!)"""
    try:
        # Eindeutige ID für Rechnung generieren
        rechnung_id = str(uuid.uuid4())
        
        # PDF speichern
        pdf_filename = f"rechnung_{rechnung_id}.pdf"
        pdf_path = os.path.join('static/pdfs', pdf_filename)
        
        with open(pdf_path, 'wb') as f:
            f.write(pdf_buffer.getvalue())
        
        # Rechnung in Datenbank speichern
        rechnung_info = {
            'id': rechnung_id,
            'filename': pdf_filename,
            'empfaenger_ic': rechnung_data['empfaenger_ic'],
            'aussteller_ic': rechnung_data['aussteller_ic'],
            'total_price': rechnung_data['total_price'],
            'services': rechnung_data['services'],
            'created_at': datetime.now().isoformat(),
            'rechnungsnummer': rechnung_data.get('rechnungsnummer', 'N/A'),
            'versicherungsart': rechnung_data.get('versicherungsart', ''),
            'abteilung': rechnung_data.get('abteilung', ''),
            'besonderheiten': rechnung_data.get('besonderheiten', ''),
            'empfaenger_discord': rechnung_data.get('empfaenger_discord', ''),
            'aussteller_discord': rechnung_data.get('aussteller_discord', '')
        }
        
        # Speichere Bot-Rechnung in einheitlicher rechnungen.json
        try:
            # Konvertiere zu einheitlichem Format
            unified_rechnung = {
                'id': rechnung_id,
                'rechnungsnummer': rechnung_info.get('rechnungsnummer', 'N/A'),
                'patient_name': rechnung_info.get('empfaenger_ic', 'Bot-Rechnung'),
                'patient_adresse': f"Discord: {rechnung_info.get('empfaenger_discord', 'N/A')}",
                'behandlungsdatum': rechnung_info.get('created_at', '')[:10] if rechnung_info.get('created_at') else '',
                'rechnungsdatum': rechnung_info.get('created_at', '')[:10] if rechnung_info.get('created_at') else '',
                'gesamtbetrag': rechnung_info.get('total_price', 0),
                'nettobetrag': rechnung_info.get('total_price', 0) * 0.84,  # Ohne MwSt
                'mwst': rechnung_info.get('total_price', 0) * 0.16,  # 19% MwSt
                'status': 'offen',
                'erstellt_von': 'Discord Bot',
                'erstellt_am': rechnung_info.get('created_at', datetime.now().isoformat()),
                'quelle': 'bot',
                'thread_id': rechnung_data.get('thread_id'),  # Thread-ID aus Bot-Daten
                'bot_data': rechnung_info  # Originale Bot-Daten für PDF-Zugriff
            }
            
            # Speichere in einheitlicher rechnungen.json
            save_rechnung(unified_rechnung)
            print(f"✅ Bot-Rechnung in rechnungen.json gespeichert: {rechnung_id}")
                
        except Exception as e:
            print(f"Fehler beim Speichern der Bot-Rechnung: {e}")
            # Fallback: Speichere trotzdem die PDF
        
        # URL zurückgeben
        website_url = f"http://localhost:8080/rechnung/{rechnung_id}"
        return website_url
        
    except Exception as e:
        print(f"Fehler beim PDF Upload: {e}")
        return None

# Discord OAuth2 Routes
@app.route('/login')
def discord_login():
    """Startet Discord OAuth2 Login"""
    # Prüfe ob Discord OAuth2 konfiguriert ist
    if not DISCORD_CONFIG['CLIENT_ID'] or not DISCORD_CONFIG['CLIENT_SECRET']:
        return render_template('error.html', 
            message="Discord OAuth2 ist nicht konfiguriert! Bitte .env Datei überprüfen."), 500
    
    # Speichere die ursprüngliche Seite (Referrer) in der Session
    next_page = request.args.get('next') or request.referrer or url_for('index')
    session['next_page'] = next_page
    print(f"🔗 Login-Weiterleitung gespeichert: {next_page}")
    
    discord_login_url = (
        f"https://discord.com/api/oauth2/authorize?"
        f"client_id={DISCORD_CONFIG['CLIENT_ID']}&"
        f"redirect_uri={DISCORD_CONFIG['REDIRECT_URI']}&"
        f"response_type=code&"
        f"scope={DISCORD_CONFIG['SCOPE']}"
    )
    return redirect(discord_login_url)

@app.route('/auth/callback')
def discord_callback():
    """Discord OAuth2 Callback"""
    code = request.args.get('code')
    if not code:
        return "Login fehlgeschlagen", 400
    
    # Tausche Code gegen Access Token
    data = {
        'client_id': DISCORD_CONFIG['CLIENT_ID'],
        'client_secret': DISCORD_CONFIG['CLIENT_SECRET'],
        'grant_type': 'authorization_code',
        'code': code,
        'redirect_uri': DISCORD_CONFIG['REDIRECT_URI']
    }
    
    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    response = requests.post('https://discord.com/api/oauth2/token', data=data, headers=headers)
    
    if response.status_code != 200:
        return "Token-Austausch fehlgeschlagen", 400
    
    token_data = response.json()
    access_token = token_data['access_token']
    
    # Hole Benutzerinformationen
    user_info = get_discord_user_info(access_token)
    if not user_info:
        return "Benutzerinformationen konnten nicht abgerufen werden", 400
    
    # SICHERE Rollen-Prüfung mit Bot-Token
    permissions = get_user_permissions(
        DISCORD_CONFIG['DISCORD_GUILD_ID'],
        user_info['id'],
        DISCORD_CONFIG['BOT_TOKEN'],
        DISCORD_CONFIG['ADMIN_ROLE_ID']
    )
    
    # Prüfe Server-Mitgliedschaft
    if not permissions['is_member']:
        return render_template('error.html', 
            message="Sie sind nicht Mitglied des Klinikum-Discord-Servers!"), 403
    
    # Speichere Benutzer in Session (SICHER mit echten Rollen)
    session['discord_user'] = {
        'id': user_info['id'],
        'username': user_info['username'],
        'discriminator': user_info.get('discriminator', '0'),
        'avatar': user_info.get('avatar'),
        'display_name': permissions['display_name'],
        'is_admin': permissions['is_admin'],  # ECHTE Rollen-Prüfung!
        'roles': permissions['roles'],
        'joined_at': permissions['joined_at'],
        'access_token': access_token
    }
    
    # Leite zur ursprünglichen Seite weiter oder zur Startseite
    next_page = session.pop('next_page', url_for('index'))
    print(f"🔗 Login erfolgreich, weiterleiten zu: {next_page}")
    return redirect(next_page)

@app.route('/admin')
@admin_required
def admin_panel():
    """Admin-Panel (nur für echte Admins)"""
    user = session['discord_user']
    rechnungen = load_rechnungen()
    
    # Admin-Statistiken
    stats = {
        'total_rechnungen': len(rechnungen),
        'total_amount': sum(r.get('total_price', 0) for r in rechnungen.values()),
        'unique_patients': len(set(r.get('empfaenger_ic', '') for r in rechnungen.values())),
        'unique_doctors': len(set(r.get('aussteller_ic', '') for r in rechnungen.values()))
    }
    
    return render_template('admin_panel.html', user=user, stats=stats, rechnungen=rechnungen)

@app.route('/refresh-permissions')
@login_required
def refresh_permissions():
    """Aktualisiert Benutzer-Berechtigungen"""
    user = session['discord_user']
    
    if refresh_user_permissions(user['id']):
        return jsonify({
            'success': True,
            'is_admin': session['discord_user']['is_admin'],
            'message': 'Berechtigungen aktualisiert'
        })
    else:
        return jsonify({
            'success': False,
            'message': 'Fehler beim Aktualisieren der Berechtigungen'
        }), 400

@app.route('/logout')
def logout():
    """Logout"""
    session.clear()
    return redirect(url_for('index'))

@app.route('/')
def index():
    """Startseite"""
    # Prüfe Login-Status
    is_logged_in = 'discord_user' in session
    user = session.get('discord_user') if is_logged_in else None
    
    return render_template('index.html', is_logged_in=is_logged_in, user=user)

@app.route('/team')
def team():
    """Dynamische Team-Seite mit Discord-Integration"""
    # Prüfe Login-Status
    is_logged_in = 'discord_user' in session
    user = session.get('discord_user') if is_logged_in else None
    
    # Lade Team-Mitglieder aus Discord
    print("🔍 Lade Team-Mitglieder...")
    team_members = get_team_members()
    print(f"📊 Team-Mitglieder geladen: {len(team_members)} Gruppen")
    
    # Berechne Statistiken
    stats = calculate_team_stats(team_members)
    
    return render_template('team.html', 
                         is_logged_in=is_logged_in, 
                         user=user, 
                         team_members=team_members,
                         stats=stats)

@app.route('/kontakt', methods=['GET', 'POST'])
def kontakt():
    """Kontaktseite mit Kontaktformular"""
    is_logged_in = 'discord_user' in session
    user = session.get('discord_user') if is_logged_in else None
    
    if request.method == 'POST':
        # Prüfe ob Benutzer eingeloggt ist
        if not is_logged_in:
            flash('Sie müssen sich mit Discord anmelden, um eine Nachricht zu senden.', 'error')
            return redirect(url_for('discord_login', next=request.url))
        
        # Formular-Daten verarbeiten
        betreff = request.form.get('betreff', '').strip()
        nachricht = request.form.get('nachricht', '').strip()
        abteilung = request.form.get('abteilung', 'Allgemein')
        
        # Validierung
        if not all([betreff, nachricht]):
            flash('Bitte füllen Sie alle Pflichtfelder aus.', 'error')
            return render_template('kontakt.html', is_logged_in=is_logged_in, user=user)
        
        # Discord Webhook senden
        try:
            # Erstelle Discord Embed-Daten
            embed_data = {
                "title": "📧 Neue Kontaktanfrage",
                "description": "Eine neue Nachricht wurde über das Kontaktformular gesendet.",
                "color": 0xFECA1B,  # Klinikum Gelb
                "timestamp": datetime.now().isoformat(),
                "fields": [
                    {
                        "name": "👤 Absender",
                        "value": f"**{user['username']}**\n<@{user['id']}>",
                        "inline": True
                    },
                    {
                        "name": "🏢 Abteilung",
                        "value": abteilung,
                        "inline": True
                    },
                    {
                        "name": "📋 Betreff",
                        "value": betreff,
                        "inline": False
                    },
                    {
                        "name": "📝 Nachricht",
                        "value": nachricht[:1000] + ("..." if len(nachricht) > 1000 else ""),
                        "inline": False
                    }
                ],
                "footer": {
                    "text": "Klinikum Hamburg Kontaktformular"
                }
            }
            
            # Füge Thumbnail hinzu wenn Avatar vorhanden und gültig
            avatar_url = user.get('avatar')
            if avatar_url and avatar_url.startswith('http'):
                embed_data["thumbnail"] = {"url": avatar_url}
                embed_data["footer"]["icon_url"] = avatar_url
            
            # Sende über Discord API direkt an Channel
            discord_api_url = f"https://discord.com/api/v10/channels/{RECHNUNG_CHANNEL_ID}/messages"
            headers = {
                "Authorization": f"Bot {BOT_TOKEN}",
                "Content-Type": "application/json"
            }
            
            payload = {
                "embeds": [embed_data]
            }
            
            response = requests.post(discord_api_url, json=payload, headers=headers)
            
            if response.status_code == 200:
                print(f"✅ Kontaktanfrage von {user['username']} erfolgreich gesendet")
                flash('Ihre Nachricht wurde erfolgreich gesendet! Unser Team wird sich schnellstmöglich bei Ihnen melden.', 'success')
            else:
                print(f"❌ Fehler beim Senden der Kontaktanfrage: {response.status_code} - {response.text}")
                flash('Fehler beim Senden der Nachricht. Bitte versuchen Sie es später erneut.', 'error')
                
            return redirect(url_for('kontakt'))
            
        except Exception as e:
            print(f"Fehler beim Senden der Kontaktanfrage: {e}")
            flash('Fehler beim Senden der Nachricht. Bitte versuchen Sie es später erneut.', 'error')
    
    return render_template('kontakt.html', is_logged_in=is_logged_in, user=user)

@app.route('/mitarbeiter')
@login_required
def mitarbeiter():
    """Mitarbeiterbereich - Nur für berechtigt Mitarbeiter"""
    # Prüfe Login-Status
    is_logged_in = 'discord_user' in session
    user = session.get('discord_user') if is_logged_in else None
    
    # Prüfe spezielle Mitarbeiter-Rolle mit sicherer Discord API
    mitarbeiter_role_id = 1340756375353032815
    
    # Hole aktuelle Rollen vom Discord-Server (sicher)
    permissions = get_user_permissions(
        DISCORD_CONFIG['DISCORD_GUILD_ID'],
        user['id'],
        DISCORD_CONFIG['BOT_TOKEN'],
        DISCORD_CONFIG['ADMIN_ROLE_ID']
    )
    
    user_roles = permissions.get('roles', [])
    
    # Prüfe ob Benutzer die Mitarbeiter-Rolle hat (String-Vergleich!)
    mitarbeiter_role_str = str(mitarbeiter_role_id)
    if mitarbeiter_role_str not in user_roles:
        return render_template('error.html', 
            message=f"Zugriff verweigert! Sie benötigen eine spezielle Mitarbeiter-Berechtigung für diesen Bereich. Ihre Rollen: {user_roles}"), 403
    
    return render_template('mitarbeiter.html', 
                         is_logged_in=is_logged_in, 
                         user=user)

@app.route('/mitarbeiter/rechnungen')
@login_required
def mitarbeiter_rechnungen():
    """Erweiterte Rechnungsverwaltung für Mitarbeiter"""
    # Prüfe Login-Status
    is_logged_in = 'discord_user' in session
    user = session.get('discord_user') if is_logged_in else None
    
    # Prüfe Mitarbeiter-Rolle
    mitarbeiter_role_id = 1340756375353032815
    permissions = get_user_permissions(
        DISCORD_CONFIG['DISCORD_GUILD_ID'],
        user['id'],
        DISCORD_CONFIG['BOT_TOKEN'],
        DISCORD_CONFIG['ADMIN_ROLE_ID']
    )
    
    user_roles = permissions.get('roles', [])
    mitarbeiter_role_str = str(mitarbeiter_role_id)
    
    if mitarbeiter_role_str not in user_roles:
        return render_template('error.html', 
            message="Zugriff verweigert! Sie benötigen Mitarbeiter-Berechtigung."), 403
    
    # Lade alle Rechnungen aus einheitlicher rechnungen.json
    rechnungen = load_rechnungen()
    print(f"🔍 Debug: {len(rechnungen)} Rechnungen geladen (Mitarbeiter + Bot)")
    print(f"🔍 Debug: Typ der ersten Rechnung: {type(rechnungen[0]) if rechnungen else 'Keine Rechnungen'}")
    for i, r in enumerate(rechnungen):
        if isinstance(r, dict):
            print(f"  - {r.get('rechnungsnummer', 'N/A')}: {r.get('patient_name', 'N/A')}")
        else:
            print(f"  - Rechnung {i}: {type(r)} - {str(r)[:50]}...")
    
    return render_template('mitarbeiter_rechnungen.html', 
                         is_logged_in=is_logged_in, 
                         user=user,
                         rechnungen=rechnungen)

# API Routes für Rechnungsverwaltung
@app.route('/api/rechnung/create', methods=['POST'])
@login_required
def api_create_rechnung():
    """Erstelle neue Rechnung via API"""
    try:
        # Prüfe Berechtigung
        user = session.get('discord_user')
        if not check_mitarbeiter_role(user):
            return jsonify({'success': False, 'message': 'Keine Berechtigung'}), 403
        
        # Sammle Formulardaten
        rechnung_data = {
            'id': str(uuid.uuid4()),
            'rechnungsnummer': generate_rechnungsnummer(),
            'patient_name': request.form.get('patient_name'),
            'patient_geburt': request.form.get('patient_geburt'),
            'patient_adresse': request.form.get('patient_adresse'),
            'behandlungsdatum': request.form.get('behandlungsdatum'),
            'behandlungsart': request.form.get('behandlungsart'),
            'rechnungsdatum': datetime.now().strftime('%Y-%m-%d'),
            'status': 'offen',
            'erstellt_von': user['username'],
            'erstellt_am': datetime.now().isoformat()
        }
        
        # Verarbeite Leistungen
        leistungen = []
        beschreibungen = request.form.getlist('leistung_beschreibung[]')
        mengen = request.form.getlist('leistung_menge[]')
        preise = request.form.getlist('leistung_preis[]')
        
        gesamtbetrag = 0
        for i, beschreibung in enumerate(beschreibungen):
            if beschreibung.strip():
                menge = int(mengen[i]) if i < len(mengen) else 1
                preis = float(preise[i]) if i < len(preise) else 0
                betrag = menge * preis
                gesamtbetrag += betrag
                
                leistungen.append({
                    'beschreibung': beschreibung,
                    'menge': menge,
                    'preis': preis,
                    'betrag': betrag
                })
        
        # MwSt berechnen
        nettobetrag = gesamtbetrag
        mwst = nettobetrag * 0.19
        gesamtbetrag_brutto = nettobetrag + mwst
        
        rechnung_data.update({
            'leistungen': leistungen,
            'nettobetrag': nettobetrag,
            'mwst': mwst,
            'gesamtbetrag': gesamtbetrag_brutto
        })
        
        # Speichere Rechnung
        print(f"💾 Debug: Speichere Mitarbeiter-Rechnung {rechnung_data['rechnungsnummer']}")
        success = save_rechnung(rechnung_data)
        print(f"💾 Debug: Speichern {'erfolgreich' if success else 'fehlgeschlagen'}")
        
        # Discord Benachrichtigung
        send_discord_notification(
            'rechnung_erstellt',
            user['id'],  # User-ID statt username für Ping
            rechnung_data
        )
        
        return jsonify({
            'success': True, 
            'message': 'Rechnung erfolgreich erstellt',
            'rechnung_id': rechnung_data['id']
        })
        
    except Exception as e:
        print(f"Fehler beim Erstellen der Rechnung: {e}")
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/rechnung/<rechnung_id>/mark-paid', methods=['POST'])
@login_required
def api_mark_paid(rechnung_id):
    """Markiere Rechnung als bezahlt"""
    try:
        user = session.get('discord_user')
        if not check_mitarbeiter_role(user):
            return jsonify({'success': False, 'message': 'Keine Berechtigung'}), 403
        
        # Lade und aktualisiere Rechnung
        rechnungen = load_rechnungen()
        rechnung = next((r for r in rechnungen if r['id'] == rechnung_id), None)
        
        if not rechnung:
            return jsonify({'success': False, 'message': 'Rechnung nicht gefunden'}), 404
        
        rechnung['status'] = 'bezahlt'
        rechnung['bezahlt_am'] = datetime.now().isoformat()
        rechnung['bezahlt_von'] = user['username']
        
        save_all_rechnungen(rechnungen)
        
        # Discord Benachrichtigung
        send_discord_notification(
            'rechnung_bezahlt',
            user['id'],  # User-ID statt username für Ping
            rechnung
        )
        
        return jsonify({'success': True, 'message': 'Rechnung als bezahlt markiert'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/rechnung/<rechnung_id>/send-reminder', methods=['POST'])
@login_required
def api_send_reminder(rechnung_id):
    """Sende Zahlungserinnerung"""
    try:
        user = session.get('discord_user')
        if not check_mitarbeiter_role(user):
            return jsonify({'success': False, 'message': 'Keine Berechtigung'}), 403
        
        rechnungen = load_rechnungen()
        rechnung = next((r for r in rechnungen if r['id'] == rechnung_id), None)
        
        if not rechnung:
            return jsonify({'success': False, 'message': 'Rechnung nicht gefunden'}), 404
        
        # Aktualisiere Erinnerung
        if 'erinnerungen' not in rechnung:
            rechnung['erinnerungen'] = []
        
        rechnung['erinnerungen'].append({
            'datum': datetime.now().isoformat(),
            'von': user['username']
        })
        
        save_all_rechnungen(rechnungen)
        
        # Discord Benachrichtigung
        send_discord_notification(
            'zahlungserinnerung',
            user['id'],  # User-ID statt username für Ping
            rechnung
        )
        
        return jsonify({'success': True, 'message': 'Zahlungserinnerung gesendet'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

@app.route('/api/rechnung/<rechnung_id>/delete', methods=['DELETE'])
@login_required
def api_delete_rechnung(rechnung_id):
    """Lösche Rechnung und Discord-Nachricht"""
    try:
        user = session['discord_user']
        
        # Prüfe Admin-Berechtigung
        if not user.get('is_admin', False):
            return jsonify({'success': False, 'message': 'Nur Administratoren können Rechnungen löschen'}), 403
        
        # Lade alle Rechnungen
        rechnungen = load_rechnungen()
        
        # Finde die Rechnung
        rechnung = None
        rechnung_index = None
        for i, r in enumerate(rechnungen):
            if r.get('id') == rechnung_id:
                rechnung = r
                rechnung_index = i
                break
        
        if not rechnung:
            return jsonify({'success': False, 'message': 'Rechnung nicht gefunden'}), 404
        
        # Lösche Discord-Nachricht falls Thread-ID vorhanden
        if rechnung.get('thread_id'):
            delete_discord_message(rechnung.get('thread_id'), rechnung.get('message_id'))
        
        # Entferne Rechnung aus Liste
        rechnungen.pop(rechnung_index)
        save_all_rechnungen(rechnungen)
        
        # Lösche PDF-Datei falls vorhanden
        if rechnung.get('quelle') == 'bot' and rechnung.get('bot_data', {}).get('filename'):
            pdf_path = os.path.join('static/pdfs', rechnung['bot_data']['filename'])
            if os.path.exists(pdf_path):
                try:
                    os.remove(pdf_path)
                    print(f"✅ PDF-Datei gelöscht: {pdf_path}")
                except Exception as e:
                    print(f"⚠️ Fehler beim Löschen der PDF-Datei: {e}")
        
        # Discord Benachrichtigung
        send_discord_notification(
            'rechnung_geloescht',
            user['id'],
            rechnung
        )
        
        return jsonify({'success': True, 'message': f'Rechnung {rechnung.get("rechnungsnummer", rechnung_id)} wurde gelöscht'})
        
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500

# Hilfsfunktionen
def check_mitarbeiter_role(user):
    """Prüft ob User Mitarbeiter-Rolle hat"""
    if not user:
        return False
    
    mitarbeiter_role_id = 1340756375353032815
    permissions = get_user_permissions(
        DISCORD_CONFIG['DISCORD_GUILD_ID'],
        user['id'],
        DISCORD_CONFIG['BOT_TOKEN'],
        DISCORD_CONFIG['ADMIN_ROLE_ID']
    )
    
    user_roles = permissions.get('roles', [])
    return str(mitarbeiter_role_id) in user_roles

def generate_rechnungsnummer():
    """Generiert neue Rechnungsnummer"""
    import time
    timestamp = int(time.time())
    return f"RG-{timestamp}"

def load_rechnungen():
    """Lädt alle Rechnungen aus JSON-Datei"""
    try:
        rechnungen_file = 'data/rechnungen.json'
        if os.path.exists(rechnungen_file):
            with open(rechnungen_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # Prüfe ob es eine Liste ist
                if isinstance(data, list):
                    return data
                else:
                    print(f"⚠️  JSON-Datei enthält keine Liste: {type(data)}")
                    # Lösche kaputte Datei und erstelle neue
                    os.remove(rechnungen_file)
        else:
            # Keine Demo-Daten - starte mit leerer Liste
            return []
            
            # Erstelle Beispiel-Rechnungen für Demo (DEAKTIVIERT)
            example_rechnungen_DISABLED = [
                {
                    'id': 'demo-1',
                    'rechnungsnummer': 'RG-2024001',
                    'patient_name': 'Max Mustermann',
                    'patient_adresse': 'Musterstraße 123, 20095 Hamburg',
                    'behandlungsdatum': '2024-09-15',
                    'behandlungsart': 'Allgemeine Untersuchung',
                    'rechnungsdatum': '2024-09-16',
                    'gesamtbetrag': 150.50,
                    'nettobetrag': 126.47,
                    'mwst': 24.03,
                    'status': 'offen',
                    'erstellt_von': 'Dr. Schmidt',
                    'erstellt_am': '2024-09-16T10:30:00',
                    'leistungen': [
                        {
                            'beschreibung': 'Allgemeine Untersuchung',
                            'menge': 1,
                            'preis': 126.47,
                            'betrag': 126.47
                        }
                    ]
                },
                {
                    'id': 'demo-2',
                    'rechnungsnummer': 'RG-2024002',
                    'patient_name': 'Anna Müller',
                    'patient_adresse': 'Hauptstraße 456, 20099 Hamburg',
                    'behandlungsdatum': '2024-09-20',
                    'behandlungsart': 'Spezialbehandlung',
                    'rechnungsdatum': '2024-09-21',
                    'gesamtbetrag': 285.00,
                    'nettobetrag': 239.50,
                    'mwst': 45.50,
                    'status': 'bezahlt',
                    'erstellt_von': 'Dr. Weber',
                    'erstellt_am': '2024-09-21T14:15:00',
                    'bezahlt_am': '2024-09-25T09:30:00',
                    'leistungen': [
                        {
                            'beschreibung': 'Spezialbehandlung',
                            'menge': 1,
                            'preis': 239.50,
                            'betrag': 239.50
                        }
                    ]
                },
                {
                    'id': 'demo-3',
                    'rechnungsnummer': 'RG-2024003',
                    'patient_name': 'Peter Schmidt',
                    'patient_adresse': 'Parkstraße 789, 20149 Hamburg',
                    'behandlungsdatum': '2024-08-10',
                    'behandlungsart': 'Nachbehandlung',
                    'rechnungsdatum': '2024-08-11',
                    'gesamtbetrag': 95.20,
                    'nettobetrag': 80.00,
                    'mwst': 15.20,
                    'status': 'überfällig',
                    'erstellt_von': 'Dr. Klein',
                    'erstellt_am': '2024-08-11T11:45:00',
                    'leistungen': [
                        {
                            'beschreibung': 'Nachbehandlung',
                            'menge': 1,
                            'preis': 80.00,
                            'betrag': 80.00
                        }
                    ]
                }
            ]
            
            # Erstelle data-Ordner falls nicht vorhanden
            os.makedirs('data', exist_ok=True)
            
            # Speichere Beispiel-Daten
            with open(rechnungen_file, 'w', encoding='utf-8') as f:
                json.dump(example_rechnungen, f, ensure_ascii=False, indent=2)
            
            return example_rechnungen
            
    except Exception as e:
        print(f"Fehler beim Laden der Rechnungen: {e}")
        return []

def save_rechnung(rechnung_data):
    """Speichert eine neue Rechnung (MITARBEITER-SYSTEM)"""
    try:
        print(f"💾 Debug: save_rechnung() aufgerufen für {rechnung_data.get('rechnungsnummer', 'N/A')}")
        rechnungen = load_rechnungen()
        print(f"💾 Debug: Aktuelle Rechnungen geladen: {len(rechnungen)} Stück")
        rechnungen.append(rechnung_data)
        print(f"💾 Debug: Neue Rechnung hinzugefügt, jetzt {len(rechnungen)} Stück")
        success = save_all_rechnungen(rechnungen)
        print(f"💾 Debug: save_all_rechnungen() Ergebnis: {success}")
        return success
    except Exception as e:
        print(f"❌ Fehler beim Speichern der Rechnung: {e}")
        return False

def save_all_rechnungen(rechnungen):
    """Speichert alle Rechnungen in JSON-Datei"""
    try:
        os.makedirs('data', exist_ok=True)
        with open('data/rechnungen.json', 'w', encoding='utf-8') as f:
            json.dump(rechnungen, f, ensure_ascii=False, indent=2)
        return True
    except Exception as e:
        print(f"Fehler beim Speichern aller Rechnungen: {e}")
        return False

def delete_discord_message(thread_id, message_id=None):
    """Löscht Discord-Nachricht im Thread"""
    try:
        import asyncio
        import threading
        
        def run_deletion():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(delete_message_async(thread_id, message_id))
        
        thread = threading.Thread(target=run_deletion, daemon=True)
        thread.start()
        
    except Exception as e:
        print(f"Fehler bei Discord-Nachricht löschen: {e}")

async def delete_message_async(thread_id, message_id=None):
    """Async Discord-Nachricht löschen"""
    try:
        import discord
        from config import BOT_TOKEN
        
        # Bot-Client erstellen
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            try:
                thread = client.get_channel(int(thread_id))
                if thread:
                    # Lösche den ganzen Thread (für Bot-Rechnungen)
                    if hasattr(thread, 'delete'):
                        await thread.delete()
                        print(f"✅ Discord-Thread {thread_id} gelöscht")
                    else:
                        print(f"⚠️ Thread {thread_id} kann nicht gelöscht werden")
                else:
                    print(f"⚠️ Thread {thread_id} nicht gefunden")
                    
            except Exception as e:
                print(f"❌ Fehler beim Löschen der Discord-Nachricht: {e}")
            finally:
                await client.close()
        
        await client.start(BOT_TOKEN)
        
    except Exception as e:
        print(f"Fehler bei async Nachricht löschen: {e}")

def send_discord_notification(action_type, user_id, rechnung_data):
    """Sendet Discord-Benachrichtigung in Rechnungs-Thread mit User-Ping"""
    try:
        import asyncio
        import threading
        
        def run_notification():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(send_notification_async(action_type, user_id, rechnung_data))
        
        thread = threading.Thread(target=run_notification, daemon=True)
        thread.start()
        
    except Exception as e:
        print(f"Fehler bei Discord-Benachrichtigung: {e}")

async def send_notification_async(action_type, user_id, rechnung_data):
    """Async Discord-Benachrichtigung"""
    try:
        import discord
        from config import BOT_TOKEN, RECHNUNG_CHANNEL_ID
        
        # Bot-Client erstellen
        intents = discord.Intents.default()
        client = discord.Client(intents=intents)
        
        @client.event
        async def on_ready():
            try:
                channel = client.get_channel(RECHNUNG_CHANNEL_ID)
                if not channel:
                    print(f"Kanal {RECHNUNG_CHANNEL_ID} nicht gefunden")
                    return
                
                # Erstelle Embed basierend auf Aktion
                embed = create_notification_embed(action_type, user_id, rechnung_data)
                
                # Lade Thread-ID direkt aus den Rechnungsdaten
                thread_id = rechnung_data.get('thread_id')
                print(f"🔍 Debug: Thread-ID aus Rechnung: {thread_id}")
                
                if thread_id:
                    # Sende in den Thread der ursprünglichen Rechnung
                    try:
                        thread = client.get_channel(int(thread_id))
                        if thread:
                            await thread.send(f"<@{user_id}>", embed=embed)
                            print(f"✅ Nachricht in Thread {thread_id} gesendet")
                        else:
                            print(f"⚠️  Thread {thread_id} nicht gefunden, sende in Hauptkanal")
                            await channel.send(f"<@{user_id}>", embed=embed)
                    except Exception as e:
                        print(f"❌ Fehler beim Senden in Thread: {e}, sende in Hauptkanal")
                        await channel.send(f"<@{user_id}>", embed=embed)
                else:
                    # Fallback: Sende in Hauptkanal wenn keine Thread-ID vorhanden
                    print(f"⚠️  Keine Thread-ID gefunden, sende in Hauptkanal")
                    await channel.send(f"<@{user_id}>", embed=embed)
                
            except Exception as e:
                print(f"Fehler beim Senden der Nachricht: {e}")
            finally:
                await client.close()
        
        await client.start(BOT_TOKEN)
        
    except Exception as e:
        print(f"Fehler bei async Benachrichtigung: {e}")

def create_notification_embed(action_type, user_id, rechnung_data):
    """Erstellt Discord-Embed für Benachrichtigung"""
    import discord
    
    if action_type == 'rechnung_erstellt':
        embed = discord.Embed(
            title="🆕 Neue Rechnung erstellt",
            description=f"Rechnung **{rechnung_data['rechnungsnummer']}** wurde erstellt",
            color=0x00ff00
        )
        embed.add_field(name="Patient", value=rechnung_data['patient_name'], inline=True)
        embed.add_field(name="Betrag", value=format_currency(rechnung_data['gesamtbetrag']), inline=True)
        embed.add_field(name="Erstellt von", value=f"<@{user_id}>", inline=True)
        
    elif action_type == 'rechnung_bezahlt':
        embed = discord.Embed(
            title="✅ Rechnung bezahlt",
            description=f"Rechnung **{rechnung_data['rechnungsnummer']}** wurde als bezahlt markiert",
            color=0x00ff00
        )
        embed.add_field(name="Patient", value=rechnung_data['patient_name'], inline=True)
        embed.add_field(name="Betrag", value=format_currency(rechnung_data['gesamtbetrag']), inline=True)
        embed.add_field(name="Markiert von", value=f"<@{user_id}>", inline=True)
        
    elif action_type == 'zahlungserinnerung':
        embed = discord.Embed(
            title="🔔 Zahlungserinnerung gesendet",
            description=f"Erinnerung für Rechnung **{rechnung_data['rechnungsnummer']}** wurde versendet",
            color=0xffa500
        )
        embed.add_field(name="Patient", value=rechnung_data['patient_name'], inline=True)
        embed.add_field(name="Betrag", value=format_currency(rechnung_data['gesamtbetrag']), inline=True)
        embed.add_field(name="Erinnerung von", value=f"<@{user_id}>", inline=True)
    
    elif action_type == 'rechnung_geloescht':
        embed = discord.Embed(
            title="🗑️ Rechnung gelöscht",
            description=f"Rechnung **{rechnung_data['rechnungsnummer']}** wurde gelöscht",
            color=0xff0000
        )
        embed.add_field(name="Patient", value=rechnung_data['patient_name'], inline=True)
        embed.add_field(name="Betrag", value=format_currency(rechnung_data['gesamtbetrag']), inline=True)
        embed.add_field(name="Gelöscht von", value=f"<@{user_id}>", inline=True)
    
    embed.timestamp = datetime.now()
    return embed

# Debug Route für CSS
@app.route('/debug/css')
def debug_css():
    """Debug-Route um CSS-Probleme zu diagnostizieren"""
    css_path = os.path.join('static', 'css', 'style.css')
    css_exists = os.path.exists(css_path)
    
    debug_info = {
        'css_file_exists': css_exists,
        'css_path': css_path,
        'static_folder': app.static_folder,
        'static_url_path': app.static_url_path,
        'current_directory': os.getcwd()
    }
    
    if css_exists:
        with open(css_path, 'r', encoding='utf-8') as f:
            debug_info['css_content_preview'] = f.read()[:200] + '...'
    
    return jsonify(debug_info)

# 404 Error Handler
@app.errorhandler(404)
def page_not_found(error):
    """Custom 404 Error Page"""
    return render_template('404.html'), 404

# 500 Error Handler
@app.errorhandler(500)
def internal_server_error(error):
    """Custom 500 Error Page"""
    return render_template('error.html', 
        message="Interner Serverfehler. Bitte versuchen Sie es später erneut."), 500

@app.route('/rechnungen')
@login_required
def rechnungen_liste():
    """Liste aller Rechnungen (gefiltert nach Benutzer)"""
    rechnungen = load_rechnungen()  # Liste
    user = session['discord_user']
    
    print(f"🔍 Debug: /rechnungen - {len(rechnungen)} Rechnungen geladen")
    
    # Admin sieht alle Rechnungen
    if user.get('is_admin', False):
        filtered_rechnungen = rechnungen
    else:
        # Normale Benutzer sehen nur ihre eigenen Rechnungen
        user_discord_name = f"{user['username']}#{user['discriminator']}" if user['discriminator'] != '0' else user['username']
        filtered_rechnungen = []
        
        for rechnung in rechnungen:
            # Prüfe ob Benutzer der Empfänger ist (für Bot-Rechnungen)
            if (rechnung.get('empfaenger_discord') == user_discord_name or 
                rechnung.get('empfaenger_discord') == user['username'] or
                rechnung.get('empfaenger_ic', '').lower() in user['username'].lower() or
                rechnung.get('patient_name', '').lower() in user['username'].lower()):
                filtered_rechnungen.append(rechnung)
    
    print(f"🔍 Debug: {len(filtered_rechnungen)} Rechnungen nach Filterung")
    return render_template('rechnungen.html', rechnungen=filtered_rechnungen, user=user)

@app.route('/rechnung/<rechnung_id>')
@login_required
def rechnung_detail(rechnung_id):
    """Einzelne Rechnung anzeigen (ALLE RECHNUNGEN)"""
    # Lade alle Rechnungen aus einheitlicher Liste
    try:
        rechnungen = load_rechnungen()
        
        print(f"🔍 Debug: Suche Rechnung {rechnung_id}")
        print(f"🔍 Debug: {len(rechnungen)} Rechnungen durchsuchen")
        
        # Suche Rechnung in Liste
        rechnung = None
        for r in rechnungen:
            if r.get('id') == rechnung_id:
                rechnung = r
                break
        
        if not rechnung:
            print(f"❌ Debug: Rechnung {rechnung_id} nicht gefunden")
            abort(404)
        
        print(f"✅ Debug: Rechnung {rechnung_id} gefunden ({rechnung.get('quelle', 'mitarbeiter')})")
        
    except Exception as e:
        print(f"❌ Fehler beim Laden der Rechnungen: {e}")
        abort(404)
    user = session['discord_user']
    
    # Prüfe Berechtigung
    if not user.get('is_admin', False):
        user_discord_name = f"{user['username']}#{user['discriminator']}" if user['discriminator'] != '0' else user['username']
        
        # Prüfe ob Benutzer berechtigt ist, diese Rechnung zu sehen
        if not (rechnung.get('empfaenger_discord') == user_discord_name or 
                rechnung.get('empfaenger_discord') == user['username'] or
                rechnung.get('empfaenger_ic', '').lower() in user['username'].lower()):
            abort(403)  # Forbidden
    return render_template('rechnung_detail.html', rechnung=rechnung)

@app.route('/rechnung/<rechnung_id>/pdf')
@login_required
def rechnung_pdf(rechnung_id):
    """PDF einer Rechnung herunterladen (ALLE RECHNUNGEN)"""
    try:
        # Lade alle Rechnungen aus einheitlicher rechnungen.json
        rechnungen = load_rechnungen()
        
        # Suche Rechnung in Liste
        rechnung = None
        for r in rechnungen:
            if r.get('id') == rechnung_id:
                rechnung = r
                break
        
        if not rechnung:
            print(f"❌ Debug: Rechnung {rechnung_id} nicht gefunden")
            abort(404)
        
        print(f"✅ Debug: Rechnung {rechnung_id} gefunden ({rechnung.get('quelle', 'mitarbeiter')})")
        
    except Exception as e:
        print(f"Fehler beim Laden der Rechnungen: {e}")
        abort(404)
    
    user = session['discord_user']
    
    # Prüfe Berechtigung (gleiche Logik wie rechnung_detail)
    if not user.get('is_admin', False):
        user_discord_name = f"{user['username']}#{user['discriminator']}" if user['discriminator'] != '0' else user['username']
        
        # Prüfe ob Benutzer berechtigt ist, diese Rechnung zu sehen
        if not (rechnung.get('empfaenger_discord') == user_discord_name or 
                rechnung.get('empfaenger_discord') == user['username'] or
                rechnung.get('empfaenger_ic', '').lower() in user['username'].lower() or
                rechnung.get('patient_name', '').lower() in user['username'].lower()):
            abort(403)  # Forbidden
    
    # PDF-Pfad bestimmen (unterschiedlich für Bot- und Mitarbeiter-Rechnungen)
    if rechnung.get('quelle') == 'bot' and rechnung.get('bot_data', {}).get('filename'):
        # Bot-Rechnung: PDF aus bot_data
        pdf_filename = rechnung['bot_data']['filename']
        pdf_path = os.path.join('static/pdfs', pdf_filename)
        patient_name = rechnung.get('patient_name', rechnung.get('empfaenger_ic', 'Unbekannt'))
    else:
        # Mitarbeiter-Rechnung: Generiere PDF on-the-fly oder verwende gespeicherte PDF
        pdf_filename = f"rechnung_{rechnung_id}.pdf"
        pdf_path = os.path.join('static/pdfs', pdf_filename)
        patient_name = rechnung.get('patient_name', 'Unbekannt')
        
        # Falls PDF nicht existiert, erstelle es (für Mitarbeiter-Rechnungen)
        if not os.path.exists(pdf_path):
            print(f"⚠️ PDF nicht gefunden, erstelle neue PDF für Mitarbeiter-Rechnung: {pdf_path}")
            # Hier könnte PDF-Generierung für Mitarbeiter-Rechnungen implementiert werden
            abort(404)  # Vorerst 404, da Mitarbeiter-PDF-Generierung noch nicht implementiert
    
    if not os.path.exists(pdf_path):
        print(f"❌ PDF-Datei nicht gefunden: {pdf_path}")
        abort(404)
    
    print(f"✅ PDF wird gesendet: {pdf_path}")
    return send_file(pdf_path, as_attachment=True, download_name=f"Rechnung_{patient_name}.pdf")

@app.route('/email/<email_id>')
def view_email_online(email_id):
    """Zeigt E-Mail online an"""
    try:
        # Lade E-Mail-Daten
        import json
        import os
        
        emails_file = 'data/sent_emails.json'
        if os.path.exists(emails_file):
            with open(emails_file, 'r', encoding='utf-8') as f:
                emails = json.load(f)
            
            if email_id in emails:
                email_data = emails[email_id]
                return render_template('email_online.html', email=email_data)
        
        abort(404)
    except Exception as e:
        print(f"Fehler beim Laden der Online-E-Mail: {e}")
        abort(404)

@app.route('/api/rechnungen')
def api_rechnungen():
    """API Endpoint für Rechnungen"""
    rechnungen = load_rechnungen()
    return jsonify(rechnungen)

def run_server():
    """Startet den Flask Server"""
    print("🌐 Flask Server startet auf http://0.0.0.0:8080")
    app.run(host='0.0.0.0', port=8080, debug=False, use_reloader=False)

def start_server_thread():
    """Startet den Server in einem separaten Thread"""
    server_thread = threading.Thread(target=run_server, daemon=True)
    server_thread.start()
    return server_thread

if __name__ == '__main__':
    run_server()
