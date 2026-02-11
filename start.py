import os
import sys
import webbrowser
import threading
import time
from pathlib import Path

def open_browser():
    """Aguarda o Flask iniciar e abre o navegador"""
    time.sleep(2)
    webbrowser.open('http://localhost:5000/index.html')

def main():
    # Inicia thread pra abrir navegador
    threading.Thread(target=open_browser, daemon=True).start()
    
    # Importa e roda o Flask
    from app import app
    app.run(debug=False, port=5000)

if __name__ == '__main__':
    main()