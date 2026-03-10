"""
PCOS Risk Prediction using Random Forest
Trains on synthetic data and exposes a predict() function for the Flask API.
"""
import os, joblib, numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report

MODEL_PATH  = os.path.join(os.path.dirname(__file__), 'pcos_model.joblib')
SCALER_PATH = os.path.join(os.path.dirname(__file__), 'pcos_scaler.joblib')

FEATURES = ['age', 'bmi', 'cycle_length', 'acne', 'excess_hair_growth',
            'weight_gain', 'irregular_periods', 'hair_loss', 'fatigue']


# ── Synthetic dataset ─────────────────────────────────────────────────────────
def _generate_dataset(n=1200, seed=42):
    rng = np.random.default_rng(seed)

    # Non-PCOS group (60 %)
    n0 = int(n * 0.60)
    d0 = pd.DataFrame({
        'age':              rng.integers(18, 45, n0),
        'bmi':              rng.normal(22, 3, n0).clip(16, 35),
        'cycle_length':     rng.integers(26, 32, n0),
        'acne':             rng.integers(0, 2, n0),
        'excess_hair_growth': rng.integers(0, 2, n0),
        'weight_gain':      rng.integers(0, 2, n0),
        'irregular_periods': rng.integers(0, 2, n0),
        'hair_loss':        rng.integers(0, 2, n0),
        'fatigue':          rng.integers(0, 2, n0),
        'pcos': 0
    })

    # PCOS group (40 %)
    n1 = n - n0
    d1 = pd.DataFrame({
        'age':              rng.integers(18, 40, n1),
        'bmi':              rng.normal(27, 4, n1).clip(18, 45),
        'cycle_length':     rng.integers(21, 60, n1),
        'acne':             rng.integers(1, 4, n1),
        'excess_hair_growth': rng.integers(1, 4, n1),
        'weight_gain':      rng.integers(1, 4, n1),
        'irregular_periods': rng.integers(1, 4, n1),
        'hair_loss':        rng.integers(1, 4, n1),
        'fatigue':          rng.integers(1, 4, n1),
        'pcos': 1
    })

    df = pd.concat([d0, d1], ignore_index=True).sample(frac=1, random_state=seed)
    return df


# ── Training ──────────────────────────────────────────────────────────────────
def train_and_save():
    df = _generate_dataset()
    X, y = df[FEATURES].values, df['pcos'].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y)

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test  = scaler.transform(X_test)

    model = RandomForestClassifier(
        n_estimators=200, max_depth=8,
        min_samples_leaf=5, random_state=42, class_weight='balanced')
    model.fit(X_train, y_train)

    print("=== PCOS Model Evaluation ===")
    print(classification_report(y_test, model.predict(X_test),
                                 target_names=['No PCOS', 'PCOS']))

    joblib.dump(model,  MODEL_PATH)
    joblib.dump(scaler, SCALER_PATH)
    print(f"Model saved → {MODEL_PATH}")
    return model, scaler


# ── Lazy-load singleton ───────────────────────────────────────────────────────
_model = _scaler = None

def _load():
    global _model, _scaler
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            train_and_save()
        _model  = joblib.load(MODEL_PATH)
        _scaler = joblib.load(SCALER_PATH)


# ── Public API ────────────────────────────────────────────────────────────────
def predict_pcos(age: float, bmi: float, cycle_length: float,
                 acne: int, excess_hair_growth: int, weight_gain: int,
                 irregular_periods: int, hair_loss: int = 0, fatigue: int = 0
                 ) -> dict:
    """
    Returns {'risk_score': float, 'risk_level': str, 'probability': float}
    Symptom severity integers: 0=none, 1=mild, 2=moderate, 3=severe.
    """
    _load()
    x = np.array([[age, bmi, cycle_length, acne, excess_hair_growth,
                   weight_gain, irregular_periods, hair_loss, fatigue]])
    x_scaled = _scaler.transform(x)
    proba     = _model.predict_proba(x_scaled)[0][1]   # P(PCOS)

    if proba < 0.35:
        level = 'low'
    elif proba < 0.65:
        level = 'medium'
    else:
        level = 'high'

    return {
        'risk_score': round(float(proba), 4),
        'risk_level':  level,
        'probability_pct': round(float(proba) * 100, 1)
    }


def get_feature_importance() -> dict:
    _load()
    return dict(zip(FEATURES, _model.feature_importances_.round(4).tolist()))


if __name__ == '__main__':
    train_and_save()
    result = predict_pcos(age=28, bmi=26.5, cycle_length=40,
                          acne=2, excess_hair_growth=2,
                          weight_gain=2, irregular_periods=3)
    print("Sample prediction:", result)
