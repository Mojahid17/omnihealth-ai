"""
==========================================
OMNIHEALTH AI — database.py
SQLAlchemy Models for MySQL
==========================================
"""

from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# ─────────────────────────────────────────
#  USER MODEL
# ─────────────────────────────────────────
class User(db.Model):
    __tablename__ = 'users'

    id            = db.Column(db.Integer, primary_key=True, autoincrement=True)
    first_name    = db.Column(db.String(80), nullable=False)
    last_name     = db.Column(db.String(80), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False, index=True)
    phone         = db.Column(db.String(20), nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role          = db.Column(db.Enum('user', 'admin'), default='user', nullable=False)
    is_active     = db.Column(db.Boolean, default=True)
    created_at    = db.Column(db.DateTime, default=datetime.utcnow)
    last_login    = db.Column(db.DateTime, nullable=True)

    # Relationships
    predictions = db.relationship('PredictionHistory', backref='user', lazy=True, cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id':         self.id,
            'first_name': self.first_name,
            'last_name':  self.last_name,
            'email':      self.email,
            'phone':      self.phone,
            'role':       self.role,
            'is_active':  self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None,
        }

    def __repr__(self):
        return f'<User {self.email}>'


# ─────────────────────────────────────────
#  PREDICTION HISTORY MODEL
# ─────────────────────────────────────────
class PredictionHistory(db.Model):
    __tablename__ = 'prediction_history'

    id               = db.Column(db.Integer, primary_key=True, autoincrement=True)
    user_id          = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    disease_type     = db.Column(db.String(50), nullable=False)   # e.g. 'Diabetes'
    input_data       = db.Column(db.Text, nullable=True)          # JSON string of input features
    prediction_result= db.Column(db.Integer, nullable=False)      # 0 = No Disease, 1 = Disease Detected
    risk_percent     = db.Column(db.Float, nullable=True)
    risk_label       = db.Column(db.String(30), nullable=True)    # Low / Moderate / High
    model_used       = db.Column(db.String(80), nullable=True)
    created_at       = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id':               self.id,
            'disease_type':     self.disease_type,
            'input_data':       self.input_data,
            'prediction_result':self.prediction_result,
            'risk_percent':     self.risk_percent,
            'risk_label':       self.risk_label,
            'model_used':       self.model_used,
            'created_at':       self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<PredictionHistory {self.disease_type} user={self.user_id}>'


# ─────────────────────────────────────────
#  HOSPITAL MODEL
# ─────────────────────────────────────────
class Hospital(db.Model):
    __tablename__ = 'hospitals'

    id          = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name        = db.Column(db.String(150), nullable=False)
    address     = db.Column(db.String(255), nullable=True)
    city        = db.Column(db.String(80), nullable=True, index=True)
    state       = db.Column(db.String(80), nullable=True)
    phone       = db.Column(db.String(20), nullable=True)
    email       = db.Column(db.String(150), nullable=True)
    website     = db.Column(db.String(200), nullable=True)
    specialties = db.Column(db.Text, nullable=True)   # Comma-separated specialties
    rating      = db.Column(db.Float, default=0.0)
    is_active   = db.Column(db.Boolean, default=True)
    created_at  = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id':          self.id,
            'name':        self.name,
            'address':     self.address,
            'city':        self.city,
            'state':       self.state,
            'phone':       self.phone,
            'email':       self.email,
            'website':     self.website,
            'specialties': self.specialties.split(',') if self.specialties else [],
            'rating':      self.rating,
            'is_active':   self.is_active,
        }

    def __repr__(self):
        return f'<Hospital {self.name}>'


# ─────────────────────────────────────────
#  FEEDBACK MODEL
# ─────────────────────────────────────────
class Feedback(db.Model):
    __tablename__ = 'feedback'

    id         = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name       = db.Column(db.String(120), nullable=False)
    email      = db.Column(db.String(150), nullable=True)
    message    = db.Column(db.Text, nullable=False)
    is_read    = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)

    def to_dict(self):
        return {
            'id':         self.id,
            'name':       self.name,
            'email':      self.email,
            'message':    self.message,
            'is_read':    self.is_read,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }

    def __repr__(self):
        return f'<Feedback from {self.name}>'