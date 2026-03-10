from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    id            = db.Column(db.Integer, primary_key=True)
    name          = db.Column(db.String(100), nullable=False)
    email         = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    age           = db.Column(db.Integer)
    height_cm     = db.Column(db.Float)
    weight_kg     = db.Column(db.Float)
    created_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    period_logs   = db.relationship('PeriodLog',      backref='user', lazy=True, cascade='all, delete-orphan')
    symptoms      = db.relationship('Symptom',         backref='user', lazy=True, cascade='all, delete-orphan')
    assessments   = db.relationship('PCOSAssessment',  backref='user', lazy=True, cascade='all, delete-orphan')
    diet_plans    = db.relationship('DietPlan',        backref='user', lazy=True, cascade='all, delete-orphan')

    def bmi(self):
        if self.height_cm and self.weight_kg:
            return round(self.weight_kg / ((self.height_cm / 100) ** 2), 1)
        return None

    def to_dict(self):
        return {
            'id': self.id, 'name': self.name, 'email': self.email,
            'age': self.age, 'height_cm': self.height_cm,
            'weight_kg': self.weight_kg, 'bmi': self.bmi(),
            'created_at': self.created_at.isoformat()
        }


class PeriodLog(db.Model):
    __tablename__ = 'period_logs'
    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    start_date      = db.Column(db.Date, nullable=False)
    end_date        = db.Column(db.Date)
    cycle_length    = db.Column(db.Integer)   # days from prev start to this start
    period_duration = db.Column(db.Integer)   # days of bleeding
    flow_intensity  = db.Column(db.String(20))  # light / medium / heavy
    pain_level      = db.Column(db.Integer)   # 1-10
    notes           = db.Column(db.Text)
    created_at      = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id, 'user_id': self.user_id,
            'start_date': self.start_date.isoformat(),
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'cycle_length': self.cycle_length,
            'period_duration': self.period_duration,
            'flow_intensity': self.flow_intensity,
            'pain_level': self.pain_level,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }


class Symptom(db.Model):
    __tablename__ = 'symptoms'
    id            = db.Column(db.Integer, primary_key=True)
    user_id       = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    date          = db.Column(db.Date, nullable=False)
    acne          = db.Column(db.Boolean, default=False)
    hair_loss     = db.Column(db.Boolean, default=False)
    excess_hair_growth = db.Column(db.Boolean, default=False)
    weight_gain   = db.Column(db.Boolean, default=False)
    fatigue       = db.Column(db.Boolean, default=False)
    mood_swings   = db.Column(db.Boolean, default=False)
    bloating      = db.Column(db.Boolean, default=False)
    cramps        = db.Column(db.Boolean, default=False)
    headache      = db.Column(db.Boolean, default=False)
    breast_tenderness = db.Column(db.Boolean, default=False)
    irregular_periods = db.Column(db.Boolean, default=False)
    notes         = db.Column(db.Text)
    created_at    = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id, 'user_id': self.user_id,
            'date': self.date.isoformat(),
            'acne': self.acne, 'hair_loss': self.hair_loss,
            'excess_hair_growth': self.excess_hair_growth,
            'weight_gain': self.weight_gain, 'fatigue': self.fatigue,
            'mood_swings': self.mood_swings, 'bloating': self.bloating,
            'cramps': self.cramps, 'headache': self.headache,
            'breast_tenderness': self.breast_tenderness,
            'irregular_periods': self.irregular_periods,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }


class PCOSAssessment(db.Model):
    __tablename__ = 'pcos_assessments'
    id              = db.Column(db.Integer, primary_key=True)
    user_id         = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    assessment_date = db.Column(db.Date, nullable=False)
    risk_score      = db.Column(db.Float)         # 0.0 – 1.0
    risk_level      = db.Column(db.String(20))    # low / medium / high
    bmi             = db.Column(db.Float)
    cycle_irregularity = db.Column(db.Boolean, default=False)
    acne_score      = db.Column(db.Integer)       # 0-3
    hair_growth_score = db.Column(db.Integer)     # 0-3
    weight_gain_score = db.Column(db.Integer)     # 0-3
    recommendations = db.Column(db.Text)
    created_at      = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id, 'user_id': self.user_id,
            'assessment_date': self.assessment_date.isoformat(),
            'risk_score': self.risk_score, 'risk_level': self.risk_level,
            'bmi': self.bmi,
            'cycle_irregularity': self.cycle_irregularity,
            'acne_score': self.acne_score,
            'hair_growth_score': self.hair_growth_score,
            'weight_gain_score': self.weight_gain_score,
            'recommendations': self.recommendations,
            'created_at': self.created_at.isoformat()
        }


class DietPlan(db.Model):
    __tablename__ = 'diet_plans'
    id             = db.Column(db.Integer, primary_key=True)
    user_id        = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    plan_date      = db.Column(db.Date, nullable=False)
    cycle_phase    = db.Column(db.String(30))   # menstrual/follicular/ovulation/luteal
    pcos_optimized = db.Column(db.Boolean, default=False)
    breakfast      = db.Column(db.Text)
    lunch          = db.Column(db.Text)
    dinner         = db.Column(db.Text)
    snacks         = db.Column(db.Text)
    calories       = db.Column(db.Integer)
    notes          = db.Column(db.Text)
    created_at     = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            'id': self.id, 'user_id': self.user_id,
            'plan_date': self.plan_date.isoformat(),
            'cycle_phase': self.cycle_phase,
            'pcos_optimized': self.pcos_optimized,
            'breakfast': self.breakfast, 'lunch': self.lunch,
            'dinner': self.dinner, 'snacks': self.snacks,
            'calories': self.calories, 'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }
