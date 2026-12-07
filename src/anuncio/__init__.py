# =================================================================
# src/anuncio/__init__.py (VERSIÓN FUNCIONAL)
# =================================================================
from flask_sqlalchemy import SQLAlchemy
from flask import Flask
import os
import secrets

# 1. Crea la instancia de db (sin app, aún)
db = SQLAlchemy()

# 2. Función para crear y configurar la aplicación
def create_app():
    app = Flask(__name__)

    # Configuración de la app
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    app.config['DEMO_MODE'] = os.environ.get('DEMO_MODE') == '1'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///gestion_activos.db' 
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # 3. Inicializa db con la app
    db.init_app(app)

    # Importa los modelos aquí para que db.create_all() los reconozca
    from . import models 
    
    return app