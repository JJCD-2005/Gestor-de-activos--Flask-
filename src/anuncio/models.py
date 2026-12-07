# =================================================================
# src/anuncio/models.py (VERSION CON STATUS DUE DATE)
# =================================================================
from flask_login import UserMixin
from sqlalchemy import Column, Integer, String, Float, ForeignKey, DateTime, Text, Date
from sqlalchemy.orm import relationship
from datetime import datetime, date 

from . import db 

class User(UserMixin, db.Model):
    __tablename__ = 'user'
    id = Column(Integer, primary_key=True)
    username = Column(String(80), unique=True, nullable=False)
    nit = Column(String(20), unique=True, nullable=True) 
    email = Column(String(120), unique=True, nullable=True) 
    password_hash = Column(String(256), nullable=False) 
    
    # Relación con Activos y Historial
    assets = relationship('Asset', back_populates='author', lazy=True)
    
    def __repr__(self):
        return f'<User {self.username}>'

class Asset(db.Model):
    __tablename__ = 'asset'
    id = Column(Integer, primary_key=True)
    title = Column(String(100), nullable=False)
    slug = Column(String(100), unique=True, nullable=False) 
    
    description = Column(Text, nullable=True) 
    life_expectancy_years = Column(Integer, default=10, nullable=False) 
    
    current_status = Column(String(50), default='Activo', nullable=False) 
    purchase_value = Column(Float, default=0.0) 
    
    purchase_date = Column(Date, nullable=False, default=date.today) # Guarda solo la fecha
    location = Column(String(100), nullable=False)
    
    # ***********************************
    # * NUEVO CAMPO DE FECHA LÍMITE *
    # ***********************************
    status_due_date = Column(Date, nullable=True) # Fecha límite para cambio de estado
    # ***********************************
    
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False)
    author = relationship('User', back_populates='assets')
    
    registration_date = Column(DateTime, default=datetime.utcnow) 
    
    # Relación con Historial de Cambios
    history = relationship('AssetHistory', back_populates='asset', lazy='dynamic', order_by="AssetHistory.change_date.desc()")
    
    def __repr__(self): 
        return f'<Asset {self.title}>'

class AssetHistory(db.Model):
    __tablename__ = 'asset_history'
    id = Column(Integer, primary_key=True)
    
    asset_id = Column(Integer, ForeignKey('asset.id'), nullable=False)
    asset = relationship('Asset', back_populates='history')
    
    user_id = Column(Integer, ForeignKey('user.id'), nullable=False)
    user = relationship('User')
    
    old_status = Column(String(50), nullable=True)
    new_status = Column(String(50), nullable=False)
    change_date = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f'<History Asset:{self.asset_id} | New Status: {self.new_status}>'