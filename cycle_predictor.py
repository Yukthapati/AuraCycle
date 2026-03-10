"""
AuraCycle — Advanced Menstrual Cycle Prediction Engine
Handles irregular cycles, PCOS-length variance, fertile window calculations,
and Bayesian-style confidence scoring.
"""

from __future__ import annotations
from datetime import date, timedelta
from statistics import mean, stdev, median
from typing import Optional
from dataclasses import dataclass, asdict
import math

# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class CyclePrediction:
    last_period_start:    str
    predicted_next_start: str
    predicted_end:        str          # estimated period end
    ovulation_date:       str
    fertile_window_start: str
    fertile_window_end:   str
    luteal_phase_start:   str
    avg_cycle_length:     float
    avg_period_duration:  float
    current_cycle_day:    int
    current_phase:        str
    days_until_next:      int
    days_until_ovulation: int
    confidence:           str          # very_high / high / medium / low
    confidence_score:     float        # 0.0 – 1.0
    regularity:           str          # very_regular / regular / somewhat_irregular / irregular
    cycle_sd:             float        # standard deviation of cycle lengths
    data_points:          int
    early_window:         str          # earliest possible next period
    late_window:          str          # latest possible next period
    phase_info:           dict

    def to_dict(self):
        return asdict(self)


# ─────────────────────────────────────────────────────────────────────────────
# Phase info descriptors
# ─────────────────────────────────────────────────────────────────────────────

PHASE_INFO = {
    "menstrual": {
        "emoji": "🌹",
        "color": "#e8587a",
        "description": "Your period is here. Rest, replenish iron, and be gentle with yourself.",
        "energy": "low",
        "exercise": "gentle yoga, walking, stretching",
        "mood": "introspective, sensitive"
    },
    "follicular": {
        "emoji": "🌱",
        "color": "#3b82f6",
        "description": "Estrogen rises. Energy builds, mood lifts, and focus sharpens.",
        "energy": "building",
        "exercise": "cardio, strength training, try new workouts",
        "mood": "optimistic, social, creative"
    },
    "ovulation": {
        "emoji": "🌸",
        "color": "#10b981",
        "description": "Peak energy and fertility window. You may feel magnetic and confident.",
        "energy": "peak",
        "exercise": "HIIT, intense cardio, team sports",
        "mood": "confident, social, communicative"
    },
    "luteal": {
        "emoji": "🍂",
        "color": "#f59e0b",
        "description": "Progesterone rises then falls. Energy slows; prioritise self-care.",
        "energy": "declining",
        "exercise": "pilates, swimming, moderate weights",
        "mood": "reflective, sensitive to stress, detail-oriented"
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# Core helpers
# ─────────────────────────────────────────────────────────────────────────────

def _cycle_lengths_from_logs(start_dates: list[date]) -> list[int]:
    """Extract valid cycle lengths from sorted start dates."""
    lengths = []
    for i in range(1, len(start_dates)):
        diff = (start_dates[i] - start_dates[i-1]).days
        if 18 <= diff <= 90:    # physiologically plausible
            lengths.append(diff)
    return lengths


def _weighted_average(lengths: list[int]) -> float:
    """More recent cycles get higher weight."""
    if not lengths: return 28.0
    n      = len(lengths)
    weights = [1 + i * 0.3 for i in range(n)]   # recency weighting
    return sum(l * w for l, w in zip(lengths, weights)) / sum(weights)


def _confidence_score(cycle_lengths: list[int], n_logs: int) -> tuple[float, str]:
    """Return (score 0-1, label)."""
    if n_logs < 2:  return 0.25, "low"
    sd = stdev(cycle_lengths) if len(cycle_lengths) > 1 else 0.0
    data_score = min(n_logs / 6, 1.0)          # caps at 6+ cycles = full score
    sd_penalty  = max(0, 1 - sd / 10)           # sd of 10 = 0 score
    score       = round((data_score * 0.5 + sd_penalty * 0.5), 3)
    if score >= 0.75: label = "very_high"
    elif score >= 0.55: label = "high"
    elif score >= 0.35: label = "medium"
    else: label = "low"
    return score, label


def _regularity(cycle_lengths: list[int]) -> str:
    if len(cycle_lengths) < 2: return "insufficient_data"
    sd = stdev(cycle_lengths)
    if sd <= 2:  return "very_regular"
    if sd <= 4:  return "regular"
    if sd <= 7:  return "somewhat_irregular"
    return "irregular"


def _current_phase(cycle_day: int, cycle_length: int) -> str:
    if cycle_day <= 5:                             return "menstrual"
    if cycle_day <= max(10, cycle_length // 2 - 4): return "follicular"
    if cycle_day <= max(14, cycle_length // 2 + 2): return "ovulation"
    return "luteal"


# ─────────────────────────────────────────────────────────────────────────────
# Main prediction function
# ─────────────────────────────────────────────────────────────────────────────

def predict_next_period(period_logs: list, default_cycle: int = 28) -> dict:
    """
    period_logs: list of objects with .start_date (date), .period_duration (int|None)
    Returns a full CyclePrediction dict.
    """
    if not period_logs:
        today = date.today()
        assumed_next = today + timedelta(days=default_cycle)
        return {
            "error": "No period logs available",
            "assumed_next": assumed_next.isoformat(),
            "message": "Log at least one period to get predictions."
        }

    start_dates  = sorted([log.start_date for log in period_logs])
    cycle_lengths = _cycle_lengths_from_logs(start_dates)
    durations    = [log.period_duration for log in period_logs if getattr(log, 'period_duration', None)]

    # Weighted average cycle length
    avg_cycle  = round(_weighted_average(cycle_lengths) if cycle_lengths else default_cycle, 1)
    avg_dur    = round(mean(durations) if durations else 5.0, 1)
    sd_cycle   = round(stdev(cycle_lengths) if len(cycle_lengths) > 1 else 0.0, 1)

    conf_score, conf_label = _confidence_score(cycle_lengths, len(period_logs))
    regularity = _regularity(cycle_lengths)

    last_start  = start_dates[-1]
    today       = date.today()
    cycle_day   = max((today - last_start).days + 1, 1)

    # Predictions
    next_start  = last_start + timedelta(days=round(avg_cycle))
    next_end    = next_start + timedelta(days=round(avg_dur) - 1)

    # Ovulation: typically 14 days before next period (luteal phase constant)
    ovulation   = next_start - timedelta(days=14)

    # Fertile window: 5 days before ovulation through 1 day after
    fertile_start = ovulation - timedelta(days=5)
    fertile_end   = ovulation + timedelta(days=1)

    # Luteal phase start (day after ovulation)
    luteal_start  = ovulation + timedelta(days=1)

    # Uncertainty window (±1 SD)
    early_window  = next_start - timedelta(days=max(round(sd_cycle), 1))
    late_window   = next_start + timedelta(days=max(round(sd_cycle), 1))

    days_until_next = (next_start - today).days
    days_until_ov   = (ovulation - today).days

    current_phase = _current_phase(cycle_day, round(avg_cycle))
    phase_info    = PHASE_INFO.get(current_phase, {})

    prediction = CyclePrediction(
        last_period_start=    last_start.isoformat(),
        predicted_next_start= next_start.isoformat(),
        predicted_end=        next_end.isoformat(),
        ovulation_date=       ovulation.isoformat(),
        fertile_window_start= fertile_start.isoformat(),
        fertile_window_end=   fertile_end.isoformat(),
        luteal_phase_start=   luteal_start.isoformat(),
        avg_cycle_length=     avg_cycle,
        avg_period_duration=  avg_dur,
        current_cycle_day=    cycle_day,
        current_phase=        current_phase,
        days_until_next=      days_until_next,
        days_until_ovulation= days_until_ov,
        confidence=           conf_label,
        confidence_score=     conf_score,
        regularity=           regularity,
        cycle_sd=             sd_cycle,
        data_points=          len(period_logs),
        early_window=         early_window.isoformat(),
        late_window=          late_window.isoformat(),
        phase_info=           phase_info
    )
    return prediction.to_dict()


# ─────────────────────────────────────────────────────────────────────────────
# Statistics
# ─────────────────────────────────────────────────────────────────────────────

def calculate_cycle_stats(period_logs: list) -> dict:
    """Comprehensive cycle statistics."""
    if len(period_logs) < 2:
        return {"message": "Need at least 2 period logs for statistics", "total_logs": len(period_logs)}

    start_dates   = sorted([log.start_date for log in period_logs])
    cycle_lengths = _cycle_lengths_from_logs(start_dates)
    durations     = [log.period_duration for log in period_logs if getattr(log, 'period_duration', None)]
    pain_vals     = [log.pain_level for log in period_logs if getattr(log, 'pain_level', None)]

    result: dict = {
        "total_cycles_logged": len(period_logs),
        "date_range": {
            "first": start_dates[0].isoformat(),
            "last":  start_dates[-1].isoformat()
        },
        "cycle_length": {},
        "period_duration": {},
        "pain": {},
        "regularity": _regularity(cycle_lengths)
    }

    if cycle_lengths:
        result["cycle_length"] = {
            "average":  round(mean(cycle_lengths), 1),
            "median":   median(cycle_lengths),
            "min":      min(cycle_lengths),
            "max":      max(cycle_lengths),
            "std_dev":  round(stdev(cycle_lengths) if len(cycle_lengths) > 1 else 0.0, 1),
            "history":  cycle_lengths
        }

    if durations:
        result["period_duration"] = {
            "average": round(mean(durations), 1),
            "min":     min(durations),
            "max":     max(durations)
        }

    if pain_vals:
        result["pain"] = {
            "average":  round(mean(pain_vals), 1),
            "max":      max(pain_vals),
            "min":      min(pain_vals)
        }

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Calendar generator — for frontend display
# ─────────────────────────────────────────────────────────────────────────────

def generate_cycle_calendar(period_logs: list, weeks_ahead: int = 8) -> list[dict]:
    """
    Returns a list of day objects for calendar rendering, spanning from
    last period start through weeks_ahead weeks.
    """
    pred = predict_next_period(period_logs)
    if "error" in pred:
        return []

    today          = date.today()
    cal_start      = date.fromisoformat(pred["last_period_start"])
    cal_end        = today + timedelta(weeks=weeks_ahead)
    next_start     = date.fromisoformat(pred["predicted_next_start"])
    next_end       = date.fromisoformat(pred["predicted_end"])
    ovulation      = date.fromisoformat(pred["ovulation_date"])
    fertile_start  = date.fromisoformat(pred["fertile_window_start"])
    fertile_end    = date.fromisoformat(pred["fertile_window_end"])

    # Collect all historical period dates
    period_date_set: set[date] = set()
    for log in period_logs:
        dur = getattr(log, 'period_duration', None) or 5
        for d in range(int(dur)):
            period_date_set.add(log.start_date + timedelta(days=d))

    days = []
    cursor = cal_start
    while cursor <= cal_end:
        d: dict = {
            "date":        cursor.isoformat(),
            "day":         cursor.day,
            "month":       cursor.month,
            "year":        cursor.year,
            "weekday":     cursor.strftime("%a"),
            "is_today":    cursor == today,
            "is_period":   cursor in period_date_set,
            "is_predicted_period": next_start <= cursor <= next_end,
            "is_ovulation":        cursor == ovulation,
            "is_fertile":          fertile_start <= cursor <= fertile_end,
            "is_past":             cursor < today,
        }
        days.append(d)
        cursor += timedelta(days=1)

    return days


# ─────────────────────────────────────────────────────────────────────────────
# Self-test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import pprint
    from datetime import date

    class MockLog:
        def __init__(self, start, dur=5, pain=4):
            self.start_date      = date.fromisoformat(start)
            self.period_duration = dur
            self.pain_level      = pain

    logs = [
        MockLog("2024-09-01", 5, 6),
        MockLog("2024-09-29", 5, 5),
        MockLog("2024-10-28", 6, 7),
        MockLog("2024-11-25", 5, 4),
        MockLog("2024-12-24", 5, 5),
    ]

    print("=== Prediction ===")
    pred = predict_next_period(logs)
    for k, v in pred.items():
        if k != "phase_info":
            print(f"  {k:30s}: {v}")

    print("\n=== Stats ===")
    pprint.pprint(calculate_cycle_stats(logs))
