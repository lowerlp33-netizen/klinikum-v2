#!/usr/bin/env python3
"""
Hauptstartdatei für Klinikum Hamburg System
Startet sowohl Discord Bot (bot.py) als auch Flask Web Server (server.py)
"""

import threading
import time
import subprocess
import sys
import os

def start_server():
    """Startet den Flask Server"""
    print("🌐 Starte Flask Web Server...")
    try:
        subprocess.run([sys.executable, "server.py"], cwd=os.getcwd())
    except Exception as e:
        print(f"❌ Fehler beim Starten des Servers: {e}")

def start_bot():
    """Startet den Discord Bot"""
    print("🤖 Starte Discord Bot...")
    try:
        subprocess.run([sys.executable, "bot.py"], cwd=os.getcwd())
    except Exception as e:
        print(f"❌ Fehler beim Starten des Bots: {e}")

def main():
    """Hauptfunktion - startet Server und Bot parallel"""
    print("🏥 Klinikum Hamburg System wird gestartet...")
    print("=" * 50)
    
    # Flask Server in separatem Thread starten
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()
    
    # Kurz warten bis Server läuft
    time.sleep(2)
    print("✅ Web Server läuft auf: http://localhost:8080")
    
    # Discord Bot im Hauptthread starten
    try:
        start_bot()
    except KeyboardInterrupt:
        print("\n🛑 System wird beendet...")
    except Exception as e:
        print(f"❌ Fehler: {e}")
    finally:
        print("👋 Auf Wiedersehen!")

if __name__ == "__main__":
    main()
