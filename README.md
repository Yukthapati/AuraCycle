# 🌸 AuraCycle — Menstrual & Hormonal Health App

A full-stack menstrual health application with PCOS/PCOD support, AI-powered cycle prediction, personalised diet recommendations, symptom tracking, health analytics dashboard, and smart reminders.

---

## 📁 Project Structure

```
AuraCycle/
│
├── backend/                          # Flask REST API
│   ├── app.py                        # Main application entry point
│   ├── requirements.txt              # Python dependencies
│   │
│   ├── models/
│   │   ├── __init__.py
│   │   └── models.py                 # SQLAlchemy ORM models
│   │
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── auth.py                   # Register, Login, Profile
│   │   ├── period.py                 # Period logging & prediction
│   │   └── health.py                 # Symptoms, PCOS, Diet
│   │
│   ├── ml/
│   │   ├── __init__.py
│   │   ├── pcos_model.py             # Random Forest PCOS predictor
│   │   ├── pcos_model.joblib         # Pre-trained model
│   │   └── pcos_scaler.joblib        # Feature scaler
│   │
│   └── utils/
│       ├── __init__.py
│       ├── diet_engine.py            # Rule-based diet recommendations
│       ├── cycle_predictor.py        # Cycle prediction engine
│       └── reminder_engine.py        # Smart reminder generator
│
├── frontend/
│   └── index.html                    # Complete React SPA (no build needed)
│
└── docs/
    └── README.md                     # This file
```

---

## 🚀 Quick Start

```bash
# 1. Install dependencies
cd backend
pip install flask pyjwt werkzeug scikit-learn numpy pandas joblib python-dateutil

# 2. Run backend
python app.py
# → http://localhost:5000 (DB + ML model auto-initialised)

# 3. Open frontend
# Open frontend/index.html in any browser
# Works offline with mock data if backend is unavailable
```

---

## 🗄️ Database Schema

### users
| Column        | Type    | Description                   |
|---------------|---------|-------------------------------|
| id            | INTEGER | Primary key                   |
| name          | TEXT    | Full name                     |
| email         | TEXT    | Unique email                  |
| password_hash | TEXT    | Werkzeug hashed password      |
| age           | INTEGER | Age in years                  |
| height_cm     | REAL    | Height in centimetres         |
| weight_kg     | REAL    | Weight in kilograms           |
| created_at    | TEXT    | Registration timestamp        |

### period_logs
| Column          | Type    | Description                   |
|-----------------|---------|-------------------------------|
| id              | INTEGER | Primary key                   |
| user_id         | INTEGER | FK → users.id                 |
| start_date      | TEXT    | Period start (YYYY-MM-DD)     |
| end_date        | TEXT    | Period end (nullable)         |
| cycle_length    | INTEGER | Days from previous start      |
| period_duration | INTEGER | Number of bleeding days       |
| flow_intensity  | TEXT    | light / medium / heavy        |
| pain_level      | INTEGER | Pain score 1–10               |
| notes           | TEXT    | Free-text notes               |
| created_at      | TEXT    | Entry timestamp               |

### symptoms
| Column              | Type    | Description               |
|---------------------|---------|---------------------------|
| id                  | INTEGER | Primary key               |
| user_id             | INTEGER | FK → users.id             |
| date                | TEXT    | Log date (YYYY-MM-DD)     |
| acne                | INTEGER | Boolean 0/1               |
| hair_loss           | INTEGER | Boolean 0/1               |
| excess_hair_growth  | INTEGER | Boolean 0/1               |
| weight_gain         | INTEGER | Boolean 0/1               |
| fatigue             | INTEGER | Boolean 0/1               |
| mood_swings         | INTEGER | Boolean 0/1               |
| bloating            | INTEGER | Boolean 0/1               |
| cramps              | INTEGER | Boolean 0/1               |
| headache            | INTEGER | Boolean 0/1               |
| breast_tenderness   | INTEGER | Boolean 0/1               |
| irregular_periods   | INTEGER | Boolean 0/1               |
| notes               | TEXT    | Free-text notes           |

### pcos_assessments
| Column              | Type    | Description               |
|---------------------|---------|---------------------------|
| id                  | INTEGER | Primary key               |
| user_id             | INTEGER | FK → users.id             |
| assessment_date     | TEXT    | Date (YYYY-MM-DD)         |
| risk_score          | REAL    | ML probability 0.0–1.0    |
| risk_level          | TEXT    | low / medium / high       |
| bmi                 | REAL    | BMI at assessment time    |
| cycle_irregularity  | INTEGER | Boolean flag              |
| acne_score          | INTEGER | Severity 0–3              |
| hair_growth_score   | INTEGER | Severity 0–3              |
| weight_gain_score   | INTEGER | Severity 0–3              |
| recommendations     | TEXT    | Generated advice text     |

### diet_plans
| Column         | Type    | Description                        |
|----------------|---------|------------------------------------|
| id             | INTEGER | Primary key                        |
| user_id        | INTEGER | FK → users.id                      |
| plan_date      | TEXT    | Plan date (YYYY-MM-DD)             |
| cycle_phase    | TEXT    | menstrual/follicular/ovulation/luteal |
| pcos_optimized | INTEGER | Boolean                            |
| breakfast      | TEXT    | Breakfast recommendation           |
| lunch          | TEXT    | Lunch recommendation               |
| dinner         | TEXT    | Dinner recommendation              |
| snacks         | TEXT    | Snacks and beverages               |
| calories       | INTEGER | Target daily calories              |
| notes          | TEXT    | Phase-specific nutritional advice  |

---

## 📡 REST API Reference

| Method | Endpoint                | Auth | Description                     |
|--------|-------------------------|------|---------------------------------|
| GET    | /api/health             | —    | Server health check             |
| POST   | /api/auth/register      | —    | Register user, returns JWT      |
| POST   | /api/auth/login         | —    | Login, returns JWT token        |
| GET    | /api/auth/profile       | JWT  | Get current user profile        |
| PUT    | /api/auth/profile       | JWT  | Update user profile             |
| POST   | /api/periods            | JWT  | Log a new period                |
| GET    | /api/periods            | JWT  | Get last 12 period logs         |
| GET    | /api/periods/predict    | JWT  | Predict next period/ovulation   |
| GET    | /api/periods/stats      | JWT  | Cycle statistics                |
| POST   | /api/symptoms           | JWT  | Log daily symptoms              |
| GET    | /api/symptoms           | JWT  | Get last 30 symptom entries     |
| POST   | /api/pcos/predict       | JWT  | Run PCOS risk assessment        |
| GET    | /api/pcos/history       | JWT  | PCOS assessment history         |
| GET    | /api/diet/recommend     | JWT  | Get today's diet plan           |
| GET    | /api/diet/history       | JWT  | Last 7 diet plans               |
| GET    | /api/dashboard          | JWT  | Full dashboard data bundle      |

---

## 🤖 PCOS ML Model

**Algorithm:** Random Forest Classifier (scikit-learn)
**Input features:** age, bmi, cycle_length, acne, excess_hair_growth, weight_gain, irregular_periods, hair_loss, fatigue
**Output:** risk_score (0.0-1.0), risk_level (low/medium/high), probability_pct

---

## 🥗 Diet Engine

32 unique meal plans across 4 phases x 2 conditions. BMI adjustments: underweight +250 kcal, overweight -200 kcal, obese -350 kcal. PCOS plans use low-GI, spearmint tea, inositol, anti-inflammatory focus.

---

## 🎨 Frontend Pages

Dashboard · Period Tracker · Symptom Tracker · PCOS Assessment · Diet Planner · Health Analytics · Reminders
