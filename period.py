from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt_identity
from datetime import date
from models.models import db, PeriodLog
from utils.cycle_predictor import predict_next_period, calculate_cycle_stats

period_bp = Blueprint('period', __name__)


@period_bp.route('/', methods=['POST'])
@jwt_required()
def add_period():
    uid  = int(get_jwt_identity())
    data = request.get_json() or {}

    if not data.get('start_date'):
        return jsonify({'error': 'start_date is required'}), 400

    try:
        start = date.fromisoformat(data['start_date'])
        end   = date.fromisoformat(data['end_date']) if data.get('end_date') else None
    except ValueError:
        return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400

    # Auto-calculate cycle length from previous log
    prev = (PeriodLog.query
            .filter_by(user_id=uid)
            .order_by(PeriodLog.start_date.desc())
            .first())
    cycle_len = (start - prev.start_date).days if prev else data.get('cycle_length')

    log = PeriodLog(
        user_id=uid,
        start_date=start,
        end_date=end,
        cycle_length=cycle_len,
        period_duration=data.get('period_duration', (end - start).days + 1 if end else None),
        flow_intensity=data.get('flow_intensity', 'medium'),
        pain_level=data.get('pain_level'),
        notes=data.get('notes')
    )
    db.session.add(log)
    db.session.commit()
    return jsonify({'message': 'Period logged', 'log': log.to_dict()}), 201


@period_bp.route('/', methods=['GET'])
@jwt_required()
def get_periods():
    uid  = int(get_jwt_identity())
    logs = (PeriodLog.query
            .filter_by(user_id=uid)
            .order_by(PeriodLog.start_date.desc())
            .limit(12).all())
    return jsonify([l.to_dict() for l in logs]), 200


@period_bp.route('/predict', methods=['GET'])
@jwt_required()
def predict():
    uid  = int(get_jwt_identity())
    logs = (PeriodLog.query
            .filter_by(user_id=uid)
            .order_by(PeriodLog.start_date.asc())
            .all())
    return jsonify(predict_next_period(logs)), 200


@period_bp.route('/stats', methods=['GET'])
@jwt_required()
def stats():
    uid  = int(get_jwt_identity())
    logs = (PeriodLog.query
            .filter_by(user_id=uid)
            .order_by(PeriodLog.start_date.asc())
            .all())
    return jsonify(calculate_cycle_stats(logs)), 200


@period_bp.route('/<int:log_id>', methods=['DELETE'])
@jwt_required()
def delete_period(log_id):
    uid = int(get_jwt_identity())
    log = PeriodLog.query.filter_by(id=log_id, user_id=uid).first_or_404()
    db.session.delete(log)
    db.session.commit()
    return jsonify({'message': 'Log deleted'}), 200
