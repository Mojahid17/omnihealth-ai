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
app.config['JWT_SECRET_KEY'] = 'omnihealth-jwt-secret-key'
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

    token = create_access_token(identity=user.id)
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

    user.last_login = datetime.utcnow()
    db.session.commit()

    token = create_access_token(identity=user.id)
    return jsonify({
        'success': True,
        'message': 'Login successful',
        'token': token,
        'user': user.to_dict()
    })


@app.route('/api/auth/profile', methods=['GET'])
@jwt_required()
def profile():
    user_id = get_jwt_identity()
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


# ─── ROUTES: Prediction History ───────────────────────────────────────────────
@app.route('/api/history', methods=['GET'])
@jwt_required()
def get_history():
    user_id = get_jwt_identity()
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
    return jsonify({
        'success': True,
        'stats': {
            'total_users': User.query.count(),
            'total_predictions': PredictionHistory.query.count(),
            'total_hospitals': Hospital.query.count(),
            'total_feedback': Feedback.query.count(),
            'predictions_today': PredictionHistory.query.filter(
                PredictionHistory.created_at >= datetime.utcnow().replace(hour=0, minute=0, second=0)
            ).count()
        }
    })

@app.route('/api/admin/users', methods=['GET'])
@jwt_required()
def admin_users():
    users = User.query.order_by(User.created_at.desc()).all()
    return jsonify({'success': True, 'users': [u.to_dict() for u in users]})

# ─── Internal helpers ─────────────────────────────────────────────────────────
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
                    user_id=user_id,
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