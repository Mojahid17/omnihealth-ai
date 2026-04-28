"""
==========================================
OMNIHEALTH AI — train_models.py
ML Model Training Script
==========================================
Run: python train_models.py
Datasets: Download from Kaggle (links in README)
  - Pima Indians Diabetes Dataset
  - Heart Disease UCI Dataset
  - Indian Liver Patient Dataset
  - Chronic Kidney Disease Dataset
"""

import os
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, classification_report
import joblib

# ─── XGBoost (optional) ──────────────────────────────────────────────────────
try:
    from xgboost import XGBClassifier
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    print("[INFO] XGBoost not installed — skipping XGB model.")

# Output directory for saved models
MODEL_DIR = os.path.join(os.path.dirname(__file__), 'models')
os.makedirs(MODEL_DIR, exist_ok=True)


# ─────────────────────────────────────────────────────────────────────────────
#  UTILITY
# ─────────────────────────────────────────────────────────────────────────────
def evaluate_models(models_dict, X_train, X_test, y_train, y_test, disease_name):
    """Train and evaluate multiple models, return best one."""
    results = {}
    best_model = None
    best_score = 0

    print(f"\n{'='*55}")
    print(f"  {disease_name.upper()} — Model Evaluation")
    print(f"{'='*55}")

    for name, model in models_dict.items():
        model.fit(X_train, y_train)
        y_pred = model.predict(X_test)
        acc = accuracy_score(y_test, y_pred)
        prec = precision_score(y_test, y_pred, average='weighted', zero_division=0)
        rec = recall_score(y_test, y_pred, average='weighted', zero_division=0)
        f1 = f1_score(y_test, y_pred, average='weighted', zero_division=0)

        results[name] = {'accuracy': acc, 'precision': prec, 'recall': rec, 'f1': f1}
        print(f"  {name:<30} Acc={acc:.3f}  F1={f1:.3f}")

        if acc > best_score:
            best_score = acc
            best_model = model

    print(f"\n  [OK] Best: {max(results, key=lambda k: results[k]['accuracy'])} (Accuracy={best_score:.3f})")
    return best_model, results


def get_base_models():
    models = {
        'Logistic Regression': LogisticRegression(max_iter=1000, random_state=42),
        'Decision Tree':       DecisionTreeClassifier(random_state=42),
        'Random Forest':       RandomForestClassifier(n_estimators=100, random_state=42),
        'SVM':                 SVC(probability=True, random_state=42),
        'KNN':                 KNeighborsClassifier(n_neighbors=5),
    }
    if XGBOOST_AVAILABLE:
        models['XGBoost'] = XGBClassifier(use_label_encoder=False, eval_metric='logloss', random_state=42)
    return models


# ─────────────────────────────────────────────────────────────────────────────
#  DIABETES
# ─────────────────────────────────────────────────────────────────────────────
def train_diabetes(csv_path='datasets/diabetes.csv'):
    """
    Pima Indians Diabetes Dataset
    Columns: Pregnancies, Glucose, BloodPressure, SkinThickness,
             Insulin, BMI, DiabetesPedigreeFunction, Age, Outcome
    """
    print("\n[Training] Diabetes Model...")
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"  [SKIP] Dataset not found at {csv_path}. Generating synthetic data.")
        df = _synthetic_diabetes()

    # Replace 0 with median for biologically impossible zero values
    zero_cols = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI']
    for col in zero_cols:
        if col in df.columns:
            df[col] = df[col].replace(0, df[col].median())

    X = df.drop('Outcome', axis=1)
    y = df['Outcome']

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)

    best_model, results = evaluate_models(get_base_models(), X_train, X_test, y_train, y_test, 'Diabetes')

    # Save model and scaler
    joblib.dump(best_model, os.path.join(MODEL_DIR, 'diabetes_model.pkl'))
    joblib.dump(scaler,     os.path.join(MODEL_DIR, 'diabetes_scaler.pkl'))
    print("  [OK] Saved: diabetes_model.pkl, diabetes_scaler.pkl")
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  HEART DISEASE
# ─────────────────────────────────────────────────────────────────────────────
def train_heart(csv_path='datasets/heart.csv'):
    """
    Heart Disease UCI Dataset
    Columns: age, sex, cp, trestbps, chol, fbs, restecg, thalach,
             exang, oldpeak, slope, ca, thal, target
    """
    print("\n[Training] Heart Disease Model...")
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"  [SKIP] Dataset not found at {csv_path}. Generating synthetic data.")
        df = _synthetic_heart()

    df.dropna(inplace=True)
    X = df.drop('target', axis=1)
    y = df['target']

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)

    best_model, results = evaluate_models(get_base_models(), X_train, X_test, y_train, y_test, 'Heart Disease')

    joblib.dump(best_model, os.path.join(MODEL_DIR, 'heart_model.pkl'))
    joblib.dump(scaler,     os.path.join(MODEL_DIR, 'heart_scaler.pkl'))
    print("  [OK] Saved: heart_model.pkl, heart_scaler.pkl")
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  LIVER DISEASE
# ─────────────────────────────────────────────────────────────────────────────
def train_liver(csv_path='datasets/liver.csv'):
    """
    Indian Liver Patient Dataset (ILPD)
    Columns: Age, Gender, Total_Bilirubin, Direct_Bilirubin,
             Alkaline_Phosphotase, Alamine_Aminotransferase, Aspartate_Aminotransferase,
             Total_Protiens, Albumin, Albumin_and_Globulin_Ratio, Dataset
    """
    print("\n[Training] Liver Disease Model...")
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"  [SKIP] Dataset not found at {csv_path}. Generating synthetic data.")
        df = _synthetic_liver()

    # Encode gender
    if 'Gender' in df.columns:
        df['Gender'] = LabelEncoder().fit_transform(df['Gender'])
    df.dropna(inplace=True)

    target_col = 'Dataset' if 'Dataset' in df.columns else 'label'
    df[target_col] = (df[target_col] == 1).astype(int)

    X = df.drop(target_col, axis=1)
    y = df[target_col]

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)

    best_model, results = evaluate_models(get_base_models(), X_train, X_test, y_train, y_test, 'Liver Disease')

    joblib.dump(best_model, os.path.join(MODEL_DIR, 'liver_model.pkl'))
    joblib.dump(scaler,     os.path.join(MODEL_DIR, 'liver_scaler.pkl'))
    print("  [OK] Saved: liver_model.pkl, liver_scaler.pkl")
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  KIDNEY DISEASE
# ─────────────────────────────────────────────────────────────────────────────
def train_kidney(csv_path='datasets/kidney.csv'):
    """
    Chronic Kidney Disease Dataset
    Columns: age, bp, sg, al, su, bu, sc, sod, pot, hemo, pcv, wbc, classification
    """
    print("\n[Training] Kidney Disease Model...")
    try:
        df = pd.read_csv(csv_path)
    except FileNotFoundError:
        print(f"  [SKIP] Dataset not found at {csv_path}. Generating synthetic data.")
        df = _synthetic_kidney()

    df.dropna(inplace=True)
    target_col = 'classification' if 'classification' in df.columns else 'label'

    # Encode target if string
    if df[target_col].dtype == object:
        df[target_col] = df[target_col].str.strip()
        df[target_col] = (df[target_col] == 'ckd').astype(int)

    X = df.drop(target_col, axis=1)
    y = df[target_col]

    # Encode remaining categorical columns
    for col in X.select_dtypes(include='object').columns:
        X[col] = LabelEncoder().fit_transform(X[col].astype(str))

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=0.2, random_state=42, stratify=y)

    best_model, results = evaluate_models(get_base_models(), X_train, X_test, y_train, y_test, 'Kidney Disease')

    joblib.dump(best_model, os.path.join(MODEL_DIR, 'kidney_model.pkl'))
    joblib.dump(scaler,     os.path.join(MODEL_DIR, 'kidney_scaler.pkl'))
    print("  [OK] Saved: kidney_model.pkl, kidney_scaler.pkl")
    return results


# ─────────────────────────────────────────────────────────────────────────────
#  SYNTHETIC DATA GENERATORS (used when CSVs are missing)
# ─────────────────────────────────────────────────────────────────────────────
def _synthetic_diabetes(n=768):
    np.random.seed(42)
    return pd.DataFrame({
        'Pregnancies': np.random.randint(0, 17, n),
        'Glucose':     np.random.normal(120, 30, n).clip(50, 300).astype(int),
        'BloodPressure': np.random.normal(70, 12, n).clip(40, 130).astype(int),
        'SkinThickness': np.random.normal(20, 8, n).clip(5, 60).astype(int),
        'Insulin':     np.random.normal(80, 60, n).clip(0, 500).astype(int),
        'BMI':         np.random.normal(31, 7, n).clip(15, 65),
        'DiabetesPedigreeFunction': np.random.exponential(0.5, n).clip(0.07, 2.5),
        'Age':         np.random.randint(21, 81, n),
        'Outcome':     np.random.randint(0, 2, n),
    })

def _synthetic_heart(n=303):
    np.random.seed(42)
    return pd.DataFrame({
        'age':       np.random.randint(30, 80, n),
        'sex':       np.random.randint(0, 2, n),
        'cp':        np.random.randint(0, 4, n),
        'trestbps':  np.random.normal(130, 20, n).clip(90, 200).astype(int),
        'chol':      np.random.normal(245, 50, n).clip(130, 560).astype(int),
        'fbs':       np.random.randint(0, 2, n),
        'restecg':   np.random.randint(0, 3, n),
        'thalach':   np.random.normal(150, 23, n).clip(70, 210).astype(int),
        'exang':     np.random.randint(0, 2, n),
        'oldpeak':   np.random.exponential(1.0, n).clip(0, 6.2),
        'slope':     np.random.randint(0, 3, n),
        'ca':        np.random.randint(0, 4, n),
        'thal':      np.random.choice([1, 2, 3], n),
        'target':    np.random.randint(0, 2, n),
    })

def _synthetic_liver(n=583):
    np.random.seed(42)
    return pd.DataFrame({
        'Age':    np.random.randint(20, 80, n),
        'Gender': np.random.randint(0, 2, n),
        'Total_Bilirubin': np.random.exponential(1.0, n).clip(0.3, 70),
        'Direct_Bilirubin': np.random.exponential(0.3, n).clip(0.1, 20),
        'Alkaline_Phosphotase': np.random.normal(200, 150, n).clip(50, 1500).astype(int),
        'Alamine_Aminotransferase': np.random.exponential(35, n).clip(5, 800).astype(int),
        'Aspartate_Aminotransferase': np.random.exponential(40, n).clip(5, 3000).astype(int),
        'Total_Protiens': np.random.normal(6.8, 1.0, n).clip(2, 12),
        'Albumin': np.random.normal(3.5, 0.7, n).clip(1, 6),
        'Albumin_and_Globulin_Ratio': np.random.normal(1.0, 0.4, n).clip(0.2, 3.0),
        'Dataset': np.random.randint(1, 3, n),
    })

def _synthetic_kidney(n=400):
    np.random.seed(42)
    return pd.DataFrame({
        'age':   np.random.randint(20, 90, n),
        'bp':    np.random.normal(80, 18, n).clip(50, 180).astype(int),
        'sg':    np.random.choice([1.005, 1.010, 1.015, 1.020, 1.025], n),
        'al':    np.random.randint(0, 6, n),
        'su':    np.random.randint(0, 6, n),
        'bu':    np.random.normal(50, 40, n).clip(10, 400).astype(int),
        'sc':    np.random.exponential(1.3, n).clip(0.5, 40),
        'sod':   np.random.normal(140, 10, n).clip(110, 165).astype(int),
        'pot':   np.random.normal(4.5, 1.2, n).clip(2.0, 10.0),
        'hemo':  np.random.normal(12.5, 2.5, n).clip(4, 18),
        'pcv':   np.random.normal(40, 8, n).clip(15, 55).astype(int),
        'wbc':   np.random.normal(8000, 3000, n).clip(3000, 25000).astype(int),
        'classification': np.random.choice(['ckd', 'notckd'], n),
    })


# ─────────────────────────────────────────────────────────────────────────────
#  MAIN
# ─────────────────────────────────────────────────────────────────────────────
if __name__ == '__main__':
    print("\n" + "="*55)
    print("  OMNIHEALTH AI — Machine Learning Training Pipeline")
    print("="*55)
    print("\nNote: Place Kaggle CSV datasets in the 'datasets/' folder.")
    print("If not found, synthetic data will be used for demo.\n")

    os.makedirs('datasets', exist_ok=True)

    train_diabetes()
    train_heart()
    train_liver()
    train_kidney()

    print("\n" + "="*55)
    print("  All models trained and saved to models/ directory!")
    print("  Run app.py to start the web server.")
    print("="*55 + "\n")