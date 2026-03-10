from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date
from models.models import db, Symptom, PCOSAssessment, DietPlan, User, PeriodLog
from ml.pcos_model import predict_pcos, get_feature_importance
from utils.diet_engine import get_diet_recommendation
from utils.cycle_predictor import predict_next_period

# ── Symptom routes ─────────────────────────────────────────────────────────────
symptom_bp = Blueprint('symptom', __name__)

BOOL_FIELDS = ['acne','hair_loss','excess_hair_growth','weight_gain',
               'fatigue','mood_swings','bloating','cramps',
               'headache','breast_tenderness','irregular_periods']

@symptom_bp.route('/', methods=['POST'])
@jwt_required()
def add_symptom():
    uid  = int(get_jwt_identity())
    data = request.get_json() or {}
    try:
        d = date.fromisoformat(data.get('date', date.today().isoformat()))
    except ValueError:
        return jsonify({'error': 'Invalid date'}), 400

    s = Symptom(user_id=uid, date=d, notes=data.get('notes'))
    for f in BOOL_FIELDS:
        setattr(s, f, bool(data.get(f, False)))
    db.session.add(s)
    db.session.commit()
    return jsonify({'message': 'Symptoms saved', 'symptom': s.to_dict()}), 201


@symptom_bp.route('/', methods=['GET'])
@jwt_required()
def get_symptoms():
    uid  = int(get_jwt_identity())
    rows = (Symptom.query.filter_by(user_id=uid)
            .order_by(Symptom.date.desc()).limit(30).all())
    return jsonify([r.to_dict() for r in rows]), 200


# ── PCOS routes ────────────────────────────────────────────────────────────────
pcos_bp = Blueprint('pcos', __name__)

@pcos_bp.route('/predict', methods=['POST'])
@jwt_required()
def pcos_predict():
    uid  = int(get_jwt_identity())
    data = request.get_json() or {}
    user = User.query.get(uid)

    bmi = data.get('bmi') or (user.bmi() if user else None) or 22.0
    age = data.get('age') or (user.age if user else None) or 25

    result = predict_pcos(
        age=age, bmi=bmi,
        cycle_length=data.get('cycle_length', 28),
        acne=data.get('acne', 0),
        excess_hair_growth=data.get('excess_hair_growth', 0),
        weight_gain=data.get('weight_gain', 0),
        irregular_periods=data.get('irregular_periods', 0),
        hair_loss=data.get('hair_loss', 0),
        fatigue=data.get('fatigue', 0)
    )

    recs = {
        'low':    'Your PCOS risk appears low. Maintain a balanced diet and regular exercise.',
        'medium': 'Moderate risk detected. Consider consulting a gynaecologist and adopting a low-GI diet.',
        'high':   'High PCOS risk. Please consult a healthcare provider. Lifestyle changes (diet, exercise, stress management) are strongly recommended.'
    }

    assessment = PCOSAssessment(
        user_id=uid,
        assessment_date=date.today(),
        risk_score=result['risk_score'],
        risk_level=result['risk_level'],
        bmi=bmi,
        cycle_irregularity=data.get('irregular_periods', 0) > 0,
        acne_score=data.get('acne', 0),
        hair_growth_score=data.get('excess_hair_growth', 0),
        weight_gain_score=data.get('weight_gain', 0),
        recommendations=recs[result['risk_level']]
    )
    db.session.add(assessment)
    db.session.commit()

    return jsonify({**result,
                    'recommendations': recs[result['risk_level']],
                    'assessment_id': assessment.id}), 200


@pcos_bp.route('/history', methods=['GET'])
@jwt_required()
def pcos_history():
    uid  = int(get_jwt_identity())
    rows = (PCOSAssessment.query.filter_by(user_id=uid)
            .order_by(PCOSAssessment.assessment_date.desc()).limit(10).all())
    return jsonify([r.to_dict() for r in rows]), 200


@pcos_bp.route('/features', methods=['GET'])
def feature_importance():
    return jsonify(get_feature_importance()), 200


# ── Diet routes ────────────────────────────────────────────────────────────────
diet_bp = Blueprint('diet', __name__)

@diet_bp.route('/recommend', methods=['GET'])
@jwt_required()
def recommend():
    uid  = int(get_jwt_identity())
    logs = (PeriodLog.query.filter_by(user_id=uid)
            .order_by(PeriodLog.start_date.asc()).all())

    prediction = predict_next_period(logs)
    cycle_day  = prediction.get('current_cycle_day', 1)
    cycle_len  = prediction.get('avg_cycle_length', 28)

    latest_pcos = (PCOSAssessment.query.filter_by(user_id=uid)
                   .order_by(PCOSAssessment.assessment_date.desc()).first())
    pcos_risk   = latest_pcos.risk_level if latest_pcos else 'low'

    plan = get_diet_recommendation(cycle_day, cycle_len, pcos_risk)

    diet = DietPlan(
        user_id=uid, plan_date=date.today(),
        cycle_phase=plan['cycle_phase'],
        pcos_optimized=plan['pcos_optimized'],
        breakfast=plan['breakfast'], lunch=plan['lunch'],
        dinner=plan['dinner'], snacks=plan['snacks'],
        calories=plan['calories'], notes=plan['notes']
    )
    db.session.add(diet)
    db.session.commit()

    return jsonify({**plan, 'plan_id': diet.id}), 200


@diet_bp.route('/history', methods=['GET'])
@jwt_required()
def diet_history():
    uid  = int(get_jwt_identity())
    rows = (DietPlan.query.filter_by(user_id=uid)
            .order_by(DietPlan.plan_date.desc()).limit(7).all())
    return jsonify([r.to_dict() for r in rows]), 200
