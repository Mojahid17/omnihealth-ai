"""
==========================================
OMNIHEALTH AI — app.py  (Flask Backend)
==========================================
Run:  pip install flask flask-cors flask-sqlalchemy flask-jwt-extended
      python app.py
"""

from flask import Flask, request, jsonify, send_from_directory, render_template
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token,
    jwt_required, get_jwt_identity
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime, timedelta
import os, json
import re
import numpy as np

# ─── ML imports (install: pip install scikit-learn joblib pandas) ───────────
try:
    import joblib
    import pandas as pd
    ML_AVAILABLE = True
except ImportError:
    ML_AVAILABLE = False
    print("[WARNING] scikit-learn / joblib not installed. Running in demo mode.")

# ─── Database import ─────────────────────────────────────────────────────────
from database import db, User, PredictionHistory, Hospital, Feedback

# ─── App setup ───────────────────────────────────────────────────────────────
app = Flask(__name__, static_folder='static', static_url_path='/static', template_folder='templates')
app.config['SECRET_KEY'] = 'omnihealth-secret-key-change-in-production'
app.config['JWT_SECRET_KEY'] = 'omnihealth-jwt-secret-key-change-in-production'
app.config['JWT_ACCESS_TOKEN_EXPIRES'] = timedelta(hours=24)
app.config['SQLALCHEMY_DATABASE_URI'] = (
    'sqlite:///omnihealth.db'
    # Change credentials above to match your MySQL setup
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

CORS(app, resources={r"/api/*": {"origins": "*"}})
jwt = JWTManager(app)
db.init_app(app)

# ─── Model paths ─────────────────────────────────────────────────────────────
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')

def load_model(name):
    """Load a saved .pkl model from the models/ directory."""
    path = os.path.join(MODEL_DIR, f'{name}_model.pkl')
    if ML_AVAILABLE and os.path.exists(path):
        return joblib.load(path)
    return None

models = {}
if ML_AVAILABLE and os.path.exists(MODEL_DIR):
    models = {
        'diabetes': load_model('diabetes'),
        'heart':    load_model('heart'),
        'liver':    load_model('liver'),
        'kidney':   load_model('kidney'),
    }

# ─── Helper: demo prediction when no model loaded ────────────────────────────
def demo_predict(disease_type, features):
    """Heuristic-based demo prediction for testing."""
    import random
    risk = sum(f * 0.5 for f in features if isinstance(f, (int, float))) % 100
    risk = max(10, min(90, abs(risk) + random.randint(-10, 10)))
    return {
        'prediction': 1 if risk > 50 else 0,
        'risk_percent': round(risk, 1),
        'risk_label': 'High Risk' if risk > 60 else 'Moderate Risk' if risk > 35 else 'Low Risk',
        'confidence': round(70 + random.random() * 20, 1),
        'model_used': 'Demo Heuristic (No model loaded)',
    }

# ─── ROUTES: Static ──────────────────────────────────────────────────────────
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login.html')
def login_page():
    return render_template('login.html')

@app.route('/prediction.html')
def prediction_page():
    return render_template('prediction.html')

# ─── ROUTES: Auth ─────────────────────────────────────────────────────────────
@app.route('/api/auth/register', methods=['POST'])
def register():
    data = request.get_json()
    required = ['first_name', 'last_name', 'email', 'password']
    if not all(k in data for k in required):
        return jsonify({'success': False, 'message': 'Missing required fields'}), 400

    if User.query.filter_by(email=data['email']).first():
        return jsonify({'success': False, 'message': 'Email already registered'}), 409

    user = User(
        first_name=data['first_name'],
        last_name=data['last_name'],
        email=data['email'],
        phone=data.get('phone', ''),
        password_hash=generate_password_hash(data['password'])
    )
    db.session.add(user)
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({
        'success': True,
        'message': 'Account created successfully',
        'token': token,
        'user': user.to_dict()
    }), 201


@app.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    user = User.query.filter_by(email=data.get('email')).first()

    if not user or not check_password_hash(user.password_hash, data.get('password', '')):
        return jsonify({'success': False, 'message': 'Invalid email or password'}), 401
    if not user.is_active:
        return jsonify({'success': False, 'message': 'Account is inactive. Please contact an administrator.'}), 403

    user.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=str(user.id))
    return jsonify({
        'success': True,
        'message': 'Login successful',
        'token': token,
        'user': user.to_dict()
    })


@app.route('/api/auth/profile', methods=['GET'])
@jwt_required()
def profile():
    user_id = int(get_jwt_identity())
    user = User.query.get(user_id)
    if not user:
        return jsonify({'success': False, 'message': 'User not found'}), 404
    return jsonify({'success': True, 'user': user.to_dict()})

# ─── ROUTES: Predictions ──────────────────────────────────────────────────────
@app.route('/api/predict/diabetes', methods=['POST'])
def predict_diabetes():
    data = request.get_json()
    try:
        features = [
            float(data.get('d_pregnancies', 0)),
            float(data.get('d_glucose', 0)),
            float(data.get('d_bp', 0)),
            float(data.get('d_skin', 0)),
            float(data.get('d_insulin', 0)),
            float(data.get('d_bmi', 0)),
            float(data.get('d_dpf', 0)),
            float(data.get('d_age', 0)),
        ]
    except (ValueError, TypeError) as e:
        return jsonify({'success': False, 'message': f'Invalid input: {str(e)}'}), 400

    result = _run_prediction('diabetes', features)

    # Store in DB if user is authenticated
    _store_prediction(request, 'Diabetes', features, result)

    result['disease'] = 'Diabetes'
    result['message'] = _get_message('diabetes', result['risk_percent'])
    result['recommendation'] = _get_recommendation('diabetes', result['risk_percent'])
    return jsonify(result)


@app.route('/api/predict/heart', methods=['POST'])
def predict_heart():
    data = request.get_json()
    try:
        features = [
            float(data.get('h_age', 0)),
            float(data.get('h_sex', 0)),
            float(data.get('h_cp', 0)),
            float(data.get('h_trestbps', 0)),
            float(data.get('h_chol', 0)),
            float(data.get('h_fbs', 0)),
            float(data.get('h_restecg', 0)),
            float(data.get('h_thalach', 0)),
            float(data.get('h_exang', 0)),
            float(data.get('h_oldpeak', 0)),
            float(data.get('h_slope', 0)),
            float(data.get('h_ca', 0)),
            float(data.get('h_thal', 0)),
        ]
    except (ValueError, TypeError) as e:
        return jsonify({'success': False, 'message': f'Invalid input: {str(e)}'}), 400

    result = _run_prediction('heart', features)
    _store_prediction(request, 'Heart Disease', features, result)

    result['disease'] = 'Heart Disease'
    result['message'] = _get_message('heart', result['risk_percent'])
    result['recommendation'] = _get_recommendation('heart', result['risk_percent'])
    return jsonify(result)


@app.route('/api/predict/liver', methods=['POST'])
def predict_liver():
    data = request.get_json()
    try:
        features = [
            float(data.get('l_age', 0)),
            float(data.get('l_gender', 0)),
            float(data.get('l_tb', 0)),
            float(data.get('l_db', 0)),
            float(data.get('l_alkphos', 0)),
            float(data.get('l_sgpt', 0)),
            float(data.get('l_sgot', 0)),
            float(data.get('l_tp', 0)),
            float(data.get('l_alb', 0)),
            float(data.get('l_agr', 0)),
        ]
    except (ValueError, TypeError) as e:
        return jsonify({'success': False, 'message': f'Invalid input: {str(e)}'}), 400

    result = _run_prediction('liver', features)
    _store_prediction(request, 'Liver Disease', features, result)

    result['disease'] = 'Liver Disease'
    result['message'] = _get_message('liver', result['risk_percent'])
    result['recommendation'] = _get_recommendation('liver', result['risk_percent'])
    return jsonify(result)


@app.route('/api/predict/kidney', methods=['POST'])
def predict_kidney():
    data = request.get_json()
    try:
        features = [
            float(data.get('k_age', 0)),
            float(data.get('k_bp', 0)),
            float(data.get('k_sg', 0)),
            float(data.get('k_al', 0)),
            float(data.get('k_su', 0)),
            float(data.get('k_bu', 0)),
            float(data.get('k_sc', 0)),
            float(data.get('k_sod', 0)),
            float(data.get('k_pot', 0)),
            float(data.get('k_hemo', 0)),
            float(data.get('k_pcv', 0)),
            float(data.get('k_wbc', 0)),
        ]
    except (ValueError, TypeError) as e:
        return jsonify({'success': False, 'message': f'Invalid input: {str(e)}'}), 400

    result = _run_prediction('kidney', features)
    _store_prediction(request, 'Kidney Disease', features, result)

    result['disease'] = 'Kidney Disease'
    result['message'] = _get_message('kidney', result['risk_percent'])
    result['recommendation'] = _get_recommendation('kidney', result['risk_percent'])
    return jsonify(result)


# ─── ROUTES: AI Chatbot ──────────────────────────────────────────────────────
@app.route('/api/chatbot', methods=['POST'])
def chatbot():
    data = request.get_json(silent=True) or {}
    message = (data.get('message') or data.get('question') or '').strip()

    if not message:
        return jsonify({
            'success': False,
            'disease': 'General Health Question',
            'risk_percent': 0,
            'risk_label': 'Low Risk',
            'answer': 'Please describe your symptoms or ask a health question so I can guide you.',
            'recommendation': 'Share symptoms such as fever, chest pain, fatigue, frequent urination, abdominal pain, or swelling.'
        }), 400

    result = _analyze_chatbot_message(message)
    result.setdefault('medical_advice', result.get('recommendation', 'Consult a qualified healthcare professional.'))
    return jsonify({'success': True, **result})


# ─── ROUTES: Prediction History ───────────────────────────────────────────────
@app.route('/api/history', methods=['GET'])
@jwt_required()
def get_history():
    user_id = int(get_jwt_identity())
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)

    records = PredictionHistory.query\
        .filter_by(user_id=user_id)\
        .order_by(PredictionHistory.created_at.desc())\
        .paginate(page=page, per_page=per_page)

    return jsonify({
        'success': True,
        'records': [r.to_dict() for r in records.items],
        'total': records.total,
        'pages': records.pages,
        'current_page': records.page
    })

# ─── ROUTES: Hospitals ────────────────────────────────────────────────────────
@app.route('/api/hospitals', methods=['GET'])
def get_hospitals():
    city = request.args.get('city', '').strip()
    disease = request.args.get('disease', '').strip()

    query = Hospital.query.filter_by(is_active=True)
    if city:
        query = query.filter(Hospital.city.ilike(f'%{city}%'))
    if disease:
        query = query.filter(Hospital.specialties.ilike(f'%{disease}%'))

    hospitals = query.order_by(Hospital.rating.desc()).limit(20).all()
    return jsonify({'success': True, 'hospitals': [h.to_dict() for h in hospitals]})


@app.route('/api/hospitals', methods=['POST'])
@jwt_required()
def add_hospital():
    """Admin-only: add a new hospital."""
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    data = request.get_json()
    hospital = Hospital(
        name=data['name'],
        address=data['address'],
        city=data['city'],
        state=data.get('state', ''),
        phone=data.get('phone', ''),
        email=data.get('email', ''),
        specialties=data.get('specialties', ''),
        rating=data.get('rating', 0.0),
    )
    db.session.add(hospital)
    db.session.commit()
    return jsonify({'success': True, 'hospital': hospital.to_dict()}), 201

# ─── ROUTES: Feedback ────────────────────────────────────────────────────────
@app.route('/api/feedback', methods=['POST'])
def submit_feedback():
    data = request.get_json()
    fb = Feedback(
        name=data.get('name', 'Anonymous'),
        email=data.get('email', ''),
        message=data.get('message', ''),
        created_at=datetime.utcnow()
    )
    db.session.add(fb)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Feedback submitted successfully'})

# ─── ROUTES: Admin ────────────────────────────────────────────────────────────
@app.route('/api/admin/stats', methods=['GET'])
@jwt_required()
def admin_stats():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    return jsonify({
        'success': True,
        'stats': {
            'total_users': User.query.count(),
            'total_admins': User.query.filter_by(role='admin').count(),
            'total_predictions': PredictionHistory.query.count(),
            'total_hospitals': Hospital.query.count(),
            'total_feedback': Feedback.query.count(),
            'unread_feedback': Feedback.query.filter_by(is_read=False).count(),
            'active_users': User.query.filter_by(is_active=True).count(),
            'inactive_users': User.query.filter_by(is_active=False).count(),
            'predictions_today': PredictionHistory.query.filter(PredictionHistory.created_at >= today_start).count()
        }
    })

@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def admin_users():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'success': True, 'users': [u.to_dict() for u in users]})

@app.route('/api/admin/users/<int:user_id>', methods=['GET'])
@jwt_required()
def admin_user_detail(user_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    user = User.query.get_or_404(user_id)
    data = user.to_dict()
    data['prediction_count'] = PredictionHistory.query.filter_by(user_id=user.id).count()
    data['recent_predictions'] = [
        _prediction_to_admin_dict(record)
        for record in PredictionHistory.query.filter_by(user_id=user.id)
        .order_by(PredictionHistory.created_at.desc())
        .limit(8)
        .all()
    ]
    return jsonify({'success': True, 'user': data})

@app.route('/api/admin/users/<int:user_id>/active', methods=['PATCH'])
@jwt_required()
def admin_update_user_active(user_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    current_admin_id = int(get_jwt_identity())
    if user_id == current_admin_id:
        return jsonify({'success': False, 'message': 'You cannot deactivate your own admin account'}), 400

    data = request.get_json(silent=True) or {}
    user = User.query.get_or_404(user_id)
    user.is_active = bool(data.get('is_active'))
    db.session.commit()
    return jsonify({'success': True, 'user': user.to_dict()})

@app.route('/api/admin/users/<int:user_id>', methods=['DELETE'])
@jwt_required()
def admin_delete_user(user_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    current_admin_id = int(get_jwt_identity())
    if user_id == current_admin_id:
        return jsonify({'success': False, 'message': 'You cannot delete your own admin account'}), 400

    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({'success': True, 'message': 'User deleted successfully'})

@app.route('/api/admin/predictions', methods=['GET'])
@jwt_required()
def admin_predictions():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    disease = request.args.get('disease', '').strip()
    query = PredictionHistory.query
    if disease:
        query = query.filter(PredictionHistory.disease_type.ilike(f'%{disease}%'))
    records = query.order_by(PredictionHistory.created_at.desc()).all()
    diseases = [
        row[0] for row in db.session.query(PredictionHistory.disease_type)
        .distinct()
        .order_by(PredictionHistory.disease_type)
        .all()
        if row[0]
    ]
    return jsonify({
        'success': True,
        'predictions': [_prediction_to_admin_dict(record) for record in records],
        'diseases': diseases
    })

@app.route('/api/admin/feedback', methods=['GET'])
@jwt_required()
def admin_feedback():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    messages = Feedback.query.order_by(Feedback.created_at.desc()).all()
    return jsonify({'success': True, 'feedback': [item.to_dict() for item in messages]})

@app.route('/api/admin/feedback/<int:feedback_id>/read', methods=['PATCH'])
@jwt_required()
def admin_update_feedback_read(feedback_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    data = request.get_json(silent=True) or {}
    feedback = Feedback.query.get_or_404(feedback_id)
    feedback.is_read = bool(data.get('is_read'))
    db.session.commit()
    return jsonify({'success': True, 'feedback': feedback.to_dict()})

@app.route('/api/admin/hospitals', methods=['GET'])
@jwt_required()
def admin_hospitals():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    hospitals = Hospital.query.order_by(Hospital.created_at.desc()).all()
    return jsonify({'success': True, 'hospitals': [h.to_dict() for h in hospitals]})

@app.route('/api/admin/hospitals', methods=['POST'])
@jwt_required()
def admin_create_hospital():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    data = request.get_json(silent=True) or {}
    required = ['name', 'address', 'city']
    if not all(data.get(field) for field in required):
        return jsonify({'success': False, 'message': 'Name, address, and city are required'}), 400

    hospital = Hospital()
    _apply_hospital_payload(hospital, data)
    db.session.add(hospital)
    db.session.commit()
    return jsonify({'success': True, 'hospital': hospital.to_dict()}), 201

@app.route('/api/admin/hospitals/<int:hospital_id>', methods=['PUT', 'PATCH'])
@jwt_required()
def admin_update_hospital(hospital_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    hospital = Hospital.query.get_or_404(hospital_id)
    data = request.get_json(silent=True) or {}
    _apply_hospital_payload(hospital, data)
    db.session.commit()
    return jsonify({'success': True, 'hospital': hospital.to_dict()})

@app.route('/api/admin/hospitals/<int:hospital_id>', methods=['DELETE'])
@jwt_required()
def admin_delete_hospital(hospital_id):
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    hospital = Hospital.query.get_or_404(hospital_id)
    db.session.delete(hospital)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Hospital deleted successfully'})

@app.route('/api/admin/analytics', methods=['GET'])
@jwt_required()
def admin_analytics():
    admin_error = _admin_required()
    if admin_error:
        return admin_error

    disease_rows = db.session.query(
        PredictionHistory.disease_type,
        db.func.count(PredictionHistory.id)
    ).group_by(PredictionHistory.disease_type).all()

    risk_rows = db.session.query(
        PredictionHistory.risk_label,
        db.func.count(PredictionHistory.id)
    ).group_by(PredictionHistory.risk_label).all()

    daily_rows = db.session.query(
        db.func.date(PredictionHistory.created_at),
        db.func.count(PredictionHistory.id)
    ).group_by(db.func.date(PredictionHistory.created_at))\
        .order_by(db.func.date(PredictionHistory.created_at))\
        .limit(14)\
        .all()

    user_growth_rows = db.session.query(
        db.func.date(User.created_at),
        db.func.count(User.id)
    ).group_by(db.func.date(User.created_at))\
        .order_by(db.func.date(User.created_at))\
        .limit(14)\
        .all()

    recent_predictions = PredictionHistory.query\
        .order_by(PredictionHistory.created_at.desc())\
        .limit(8)\
        .all()
    recent_feedback = Feedback.query\
        .order_by(Feedback.created_at.desc())\
        .limit(6)\
        .all()

    return jsonify({
        'success': True,
        'analytics': {
            'disease_counts': [{'label': row[0] or 'Unknown', 'count': row[1]} for row in disease_rows],
            'risk_counts': [{'label': row[0] or 'Unknown', 'count': row[1]} for row in risk_rows],
            'daily_predictions': [{'date': str(row[0]), 'count': row[1]} for row in daily_rows],
            'user_growth': [{'date': str(row[0]), 'count': row[1]} for row in user_growth_rows],
            'recent_predictions': [_prediction_to_admin_dict(record) for record in recent_predictions],
            'recent_feedback': [item.to_dict() for item in recent_feedback],
        }
    })

@app.route("/admin-dashboard", strict_slashes=False)
@app.route("/admin_dashboard", strict_slashes=False)
def admin_dashboard_page():
    return render_template(
        "admin_dashboard.html"
    )

@app.route("/admin", strict_slashes=False)
def admin_page():
    return render_template(
        "admin_dashboard.html"
    )

# ─── Internal helpers ─────────────────────────────────────────────────────────
def _admin_required():
    """Return an error response unless the current JWT belongs to an admin."""
    user = User.query.get(int(get_jwt_identity()))
    if not user or user.role != 'admin':
        return jsonify({'success': False, 'message': 'Admin access required'}), 403
    return None


def _prediction_to_admin_dict(record):
    user = record.user
    data = record.to_dict()
    data['user_id'] = record.user_id
    data['user'] = {
        'id': user.id,
        'name': f'{user.first_name} {user.last_name}'.strip(),
        'email': user.email,
    } if user else None
    return data


def _apply_hospital_payload(hospital, data):
    for field in ['name', 'address', 'city', 'state', 'phone', 'email', 'website']:
        if field in data:
            setattr(hospital, field, data.get(field) or '')

    if 'specialties' in data:
        specialties = data.get('specialties')
        if isinstance(specialties, list):
            hospital.specialties = ','.join(str(item).strip() for item in specialties if str(item).strip())
        else:
            hospital.specialties = str(specialties or '').strip()

    if 'rating' in data:
        try:
            hospital.rating = float(data.get('rating') or 0)
        except (TypeError, ValueError):
            hospital.rating = 0.0

    if 'is_active' in data:
        hospital.is_active = bool(data.get('is_active'))


def _analyze_chatbot_message(message):
    """Analyze natural-language symptoms with deterministic medical triage rules."""
    text = re.sub(r'\s+', ' ', message.lower()).strip()

    knowledge = [
        {
            'disease': 'Possible Diabetes',
            'symptoms': {
                'frequent urination': 18, 'urination': 12, 'thirst': 18, 'increased thirst': 18,
                'urinate': 16, 'urinating': 16, 'pee': 10,
                'dry mouth': 8, 'blurred vision': 12, 'slow wound': 12, 'weight loss': 10,
                'fatigue': 8, 'sugar': 10, 'glucose': 10, 'tingling': 8
            },
            'answer': 'Frequent urination, thirst, fatigue, blurred vision, and unexplained weight changes can be associated with diabetes risk.',
            'recommendation': 'Check fasting blood glucose or HbA1c and consult a physician or endocrinologist, especially if symptoms are persistent.'
        },
        {
            'disease': 'Possible Heart Disease',
            'symptoms': {
                'chest pain': 28, 'chest pressure': 26, 'shortness of breath': 20,
                'breathlessness': 18, 'left arm pain': 18, 'jaw pain': 14,
                'palpitation': 14, 'palpitations': 14, 'dizziness': 10, 'sweating': 10,
                'cholesterol': 8
            },
            'answer': 'Chest pain, breathlessness, sweating, palpitations, dizziness, or pain spreading to the arm or jaw can indicate cardiovascular risk.',
            'recommendation': 'Seek urgent medical care immediately for chest pain, severe breathlessness, fainting, or pain radiating to the arm/jaw.'
        },
        {
            'disease': 'Possible Kidney Disease',
            'symptoms': {
                'swelling': 16, 'swollen feet': 18, 'ankle swelling': 18, 'leg swelling': 16,
                'reduced urine': 18, 'less urine': 18, 'foamy urine': 14, 'blood in urine': 18,
                'creatinine': 14, 'fatigue': 8, 'high blood pressure': 10, 'back pain': 6
            },
            'answer': 'Swelling, urine changes, fatigue, high blood pressure, or abnormal creatinine can be warning signs of kidney problems.',
            'recommendation': 'Consider kidney function tests such as creatinine, urea, urine routine, and consult a physician or nephrologist.'
        },
        {
            'disease': 'Possible Liver Disease',
            'symptoms': {
                'jaundice': 26, 'yellow eyes': 24, 'yellow skin': 24, 'dark urine': 16,
                'pale stool': 14, 'abdominal pain': 12, 'right upper abdomen': 16,
                'loss of appetite': 10, 'nausea': 8, 'vomiting': 8, 'fatigue': 8,
                'bilirubin': 12
            },
            'answer': 'Yellow eyes or skin, dark urine, pale stool, appetite loss, nausea, and upper abdominal pain may point toward liver or bile-related issues.',
            'recommendation': 'Get liver function tests and consult a physician or gastroenterologist if jaundice or dark urine is present.'
        },
        {
            'disease': 'Possible Hypertension',
            'symptoms': {
                'high blood pressure': 30, 'hypertension': 30, 'bp': 16,
                'headache': 10, 'dizziness': 10, 'blurred vision': 10,
                'nosebleed': 10, 'chest pain': 8
            },
            'answer': 'Headache, dizziness, blurred vision, nosebleeds, or known high BP readings may suggest hypertension risk.',
            'recommendation': 'Measure blood pressure correctly, repeat readings, reduce salt intake, and consult a doctor for persistent readings above normal.'
        },
        {
            'disease': 'Possible Fever or Viral Illness',
            'symptoms': {
                'fever': 24, 'temperature': 18, 'chills': 14, 'body ache': 12,
                'headache': 8, 'cough': 10, 'sore throat': 10, 'runny nose': 8,
                'fatigue': 8
            },
            'answer': 'Fever with chills, body ache, cough, sore throat, or headache commonly occurs with viral fever, flu-like illness, or other infections.',
            'recommendation': 'Rest, hydrate, monitor temperature, and seek medical advice if fever is high, lasts more than 3 days, or breathing worsens.'
        },
        {
            'disease': 'Possible Infection',
            'symptoms': {
                'infection': 24, 'pus': 18, 'redness': 12, 'swelling': 10,
                'pain': 8, 'burning urination': 20, 'burning urine': 20,
                'frequent urination': 8, 'fever': 12, 'wound': 10
            },
            'answer': 'Fever, redness, swelling, pus, wound pain, or burning urination may indicate an infection that needs attention.',
            'recommendation': 'Avoid self-medicating with antibiotics. Consult a healthcare professional for examination and appropriate tests.'
        },
        {
            'disease': 'Possible Fatigue Related Condition',
            'symptoms': {
                'fatigue': 22, 'tired': 18, 'weakness': 18, 'low energy': 16,
                'sleepy': 8, 'dizziness': 6, 'weight loss': 8, 'pale': 8,
                'stress': 6
            },
            'answer': 'Persistent fatigue or weakness can be related to anemia, thyroid imbalance, infection, diabetes, sleep problems, stress, or nutritional deficiency.',
            'recommendation': 'If fatigue persists, consider basic tests such as CBC, thyroid profile, glucose, vitamin levels, and consult a doctor.'
        },
    ]

    scored = []
    for item in knowledge:
        matched = []
        score = 0
        for symptom, weight in item['symptoms'].items():
            if symptom in text:
                matched.append(symptom)
                score += weight
        if matched:
            scored.append((score, matched, item))

    if not scored:
        return _general_chatbot_answer(text)

    scored.sort(key=lambda row: row[0], reverse=True)
    score, matched, best = scored[0]

    multi_symptom_bonus = min(18, max(0, len(matched) - 1) * 6)
    urgent_bonus = 12 if any(term in text for term in [
        'severe', 'unconscious', 'fainting', 'can not breathe', "can't breathe",
        'very high fever', 'blood in urine', 'chest pain'
    ]) else 0
    risk_percent = min(95, max(18, score + multi_symptom_bonus + urgent_bonus))
    risk_label = _risk_label(risk_percent)
    matched_text = ', '.join(matched[:5])

    return {
        'disease': best['disease'],
        'risk_percent': risk_percent,
        'risk_label': risk_label,
        'answer': f"{best['answer']} Your described symptom pattern includes: {matched_text}. This is a screening-style assessment, not a diagnosis.",
        'recommendation': best['recommendation']
    }


def _general_chatbot_answer(text):
    general_topics = {
        'bmi': 'BMI is Body Mass Index, calculated from weight and height. A higher BMI can increase diabetes, blood pressure, and heart disease risk.',
        'glucose': 'Fasting glucose is commonly used to screen diabetes risk. Persistently high readings should be reviewed by a doctor.',
        'cholesterol': 'High cholesterol can increase cardiovascular risk and is usually assessed with a lipid profile.',
        'blood pressure': 'Blood pressure consistently above normal should be monitored and discussed with a healthcare professional.',
        'prediction': 'Use the prediction section to enter medical parameters for diabetes, heart, liver, or kidney risk analysis.',
        'hospital': 'Use the hospital section after prediction results to find nearby care options.'
    }

    for topic, answer in general_topics.items():
        if topic in text:
            return {
                'disease': 'General Health Guidance',
                'risk_percent': 20,
                'risk_label': 'Low Risk',
                'answer': answer,
                'recommendation': 'For personal medical decisions, use measured health data and consult a qualified healthcare professional.'
            }

    return {
        'disease': 'General Symptom Review',
        'risk_percent': 25,
        'risk_label': 'Low Risk',
        'answer': 'I can help review symptoms and health questions. Please include details such as symptom names, duration, age, fever, pain location, and severity for a more useful screening response.',
        'recommendation': 'If symptoms are severe, sudden, worsening, or involve chest pain, breathing trouble, confusion, fainting, or heavy bleeding, seek urgent medical care.'
    }


def _run_prediction(disease_type, features):
    """Run ML model or fall back to demo."""
    model = models.get(disease_type)
    if model and ML_AVAILABLE:
        try:
            arr = np.array(features).reshape(1, -1)
            prediction = int(model.predict(arr)[0])
            proba = model.predict_proba(arr)[0]
            risk_percent = round(float(max(proba)) * 100, 1)
            return {
                'success': True,
                'prediction': prediction,
                'risk_percent': risk_percent,
                'risk_label': _risk_label(risk_percent),
                'confidence': risk_percent,
                'model_used': 'Random Forest Classifier',
            }
        except Exception as e:
            print(f"Model error: {e}")
    return {**demo_predict(disease_type, features), 'success': True}


def _risk_label(percent):
    if percent > 60: return 'High Risk'
    if percent > 35: return 'Moderate Risk'
    return 'Low Risk'


def _get_message(disease, risk):
    messages = {
        'diabetes': {
            'high': 'Your parameters suggest elevated diabetes risk. Glucose or BMI levels require attention.',
            'mod': 'Moderate diabetes indicators detected. Monitor blood glucose regularly.',
            'low': 'Parameters are in healthy ranges. Maintain your current lifestyle.',
        },
        'heart': {
            'high': 'Cardiovascular indicators suggest high heart disease risk. Consult a cardiologist.',
            'mod': 'Moderate cardiovascular risk detected. Lifestyle modifications recommended.',
            'low': 'Heart health indicators look favorable. Keep exercising and eating well.',
        },
        'liver': {
            'high': 'Liver enzyme levels indicate potential hepatic distress. Consult a gastroenterologist.',
            'mod': 'Some liver markers slightly elevated. Follow up with a doctor.',
            'low': 'Liver function markers appear healthy.',
        },
        'kidney': {
            'high': 'Kidney parameters suggest possible CKD risk. Consult a nephrologist promptly.',
            'mod': 'Moderate kidney risk detected. Monitor creatinine and blood pressure.',
            'low': 'Kidney health indicators are within normal limits.',
        }
    }
    level = 'high' if risk > 60 else 'mod' if risk > 35 else 'low'
    return messages.get(disease, {}).get(level, 'Analysis complete. Consult a healthcare professional.')


def _get_recommendation(disease, risk):
    if risk > 50:
        return 'We strongly recommend consulting a healthcare professional immediately and finding a nearby hospital.'
    elif risk > 35:
        return 'Schedule a follow-up with your doctor and monitor relevant health parameters.'
    return 'Maintain a healthy lifestyle with regular exercise, balanced diet, and routine check-ups.'


def _store_prediction(request, disease_name, features, result):
    """Store prediction in DB if JWT token present."""
    try:
        token = request.headers.get('Authorization', '').replace('Bearer ', '')
        if token:
            from flask_jwt_extended import decode_token
            data = decode_token(token)
            user_id = data.get('sub')
            if user_id:
                record = PredictionHistory(
                    user_id=int(user_id),
                    disease_type=disease_name,
                    input_data=json.dumps(features),
                    prediction_result=result.get('prediction', 0),
                    risk_percent=result.get('risk_percent', 0.0),
                    risk_label=result.get('risk_label', ''),
                    model_used=result.get('model_used', 'Unknown'),
                    created_at=datetime.utcnow()
                )
                db.session.add(record)
                db.session.commit()
    except Exception:
        pass  # Don't fail prediction if history storage fails


def _seed_hospitals():
    """Seed default hospitals if table is empty."""
    if Hospital.query.count() == 0:
        hospitals = [
            Hospital(name='AIIMS Bhubaneswar', address='Sijua, Patrapada', city='Bhubaneswar',
                     state='Odisha', phone='+916742476789', specialties='Cardiology,Endocrinology,Nephrology', rating=4.8),
            Hospital(name='SCB Medical College', address='Mangalabag', city='Cuttack',
                     state='Odisha', phone='+916712501571', specialties='Multi-Specialty,Diabetes Care', rating=4.6),
            Hospital(name='Apollo Hospitals', address='Plot 251, Sainik School Road', city='Bhubaneswar',
                     state='Odisha', phone='+916742660000', specialties='Liver Transplant,Heart Surgery', rating=4.5),
            Hospital(name='Kalinga Hospital', address='Nayapalli', city='Bhubaneswar',
                     state='Odisha', phone='+916742553141', specialties='Nephrology,Urology', rating=4.4),
        ]
        db.session.bulk_save_objects(hospitals)
        db.session.commit()
        print("[OK] Default hospitals seeded.")

# ─── DB Init & Run ────────────────────────────────────────────────────────────
if __name__ == '__main__':
    with app.app_context():
        try:
            db.create_all()
            print("[OK] Database tables created.")
            _seed_hospitals()
        except Exception as e:
            print(f"[DB ERROR] {e} — running without database.")
    
    app.run(debug=False, host='0.0.0.0', port=5000)
