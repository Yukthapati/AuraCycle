"""
AuraCycle — Reminder / Notification System
Generates smart reminders based on cycle predictions.
Returns structured reminder objects consumable by frontend push notifications.
"""

from __future__ import annotations
from datetime import date, datetime, timedelta, timezone
from dataclasses import dataclass, asdict, field
from typing import Optional
import json

# ─────────────────────────────────────────────────────────────────────────────
# Reminder definitions
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class Reminder:
    id:           str
    type:         str          # period | ovulation | fertile | hydration | exercise | supplement | mood | insight
    title:        str
    body:          str
    emoji:        str
    priority:     str          # high | medium | low
    trigger_date: str          # ISO date
    days_before:  int          # how many days before event this fires
    category:     str          # health | cycle | lifestyle | pcos
    action_url:   str = ""     # deeplink: e.g. /tracker, /diet
    dismissed:    bool = False

    def to_dict(self): return asdict(self)


# ─────────────────────────────────────────────────────────────────────────────
# Reminder generator
# ─────────────────────────────────────────────────────────────────────────────

def generate_reminders(
    prediction:   dict,
    condition:    str  = "normal",
    pcos_risk:    str  = "low",
    today:        date | None = None
) -> list[dict]:
    """
    Generate smart reminders based on cycle prediction data.
    Returns list of Reminder dicts sorted by trigger_date.
    """
    today = today or date.today()
    reminders: list[Reminder] = []
    rid = 0

    def next_id() -> str:
        nonlocal rid; rid += 1; return f"rem_{rid:03d}"

    # ── Abort if no prediction data ────────────────────────────────────────
    if "error" in prediction:
        reminders.append(Reminder(
            id=next_id(), type="insight", title="Start tracking your cycle",
            body="Log your first period to unlock predictions, reminders, and diet plans.",
            emoji="🌸", priority="high", trigger_date=today.isoformat(),
            days_before=0, category="cycle", action_url="/tracker"
        ))
        return [r.to_dict() for r in reminders]

    next_period  = date.fromisoformat(prediction["predicted_next_start"])
    ovulation    = date.fromisoformat(prediction["ovulation_date"])
    fertile_s    = date.fromisoformat(prediction["fertile_window_start"])
    fertile_e    = date.fromisoformat(prediction["fertile_window_end"])
    curr_phase   = prediction.get("current_phase", "follicular")
    confidence   = prediction.get("confidence", "medium")

    # ── Period approaching reminders ────────────────────────────────────────
    for days_before, priority in [(7, "medium"), (3, "high"), (1, "high")]:
        trigger = next_period - timedelta(days=days_before)
        if trigger >= today:
            reminders.append(Reminder(
                id=next_id(), type="period",
                title=f"Period in {days_before} day{'s' if days_before>1 else ''}",
                body=f"Your next period is expected around {next_period.strftime('%B %d')}. Prepare your supplies and consider gentle exercise.",
                emoji="🩸", priority=priority,
                trigger_date=trigger.isoformat(),
                days_before=days_before, category="cycle", action_url="/tracker"
            ))

    # Period start day reminder
    if next_period >= today:
        reminders.append(Reminder(
            id=next_id(), type="period",
            title="Period expected today",
            body="Your cycle is predicted to start today. Track it in the app to improve future predictions.",
            emoji="📅", priority="high",
            trigger_date=next_period.isoformat(),
            days_before=0, category="cycle", action_url="/tracker"
        ))

    # ── Ovulation reminders ─────────────────────────────────────────────────
    for days_before in [2, 0]:
        trigger = ovulation - timedelta(days=days_before)
        if trigger >= today:
            label = f"in {days_before} days" if days_before else "today"
            reminders.append(Reminder(
                id=next_id(), type="ovulation",
                title=f"Ovulation {label}",
                body=f"You are near your ovulation window ({ovulation.strftime('%B %d')}). Energy peaks now — great for intense workouts!",
                emoji="🌸", priority="medium",
                trigger_date=trigger.isoformat(),
                days_before=days_before, category="cycle", action_url="/dashboard"
            ))

    # ── Fertile window ──────────────────────────────────────────────────────
    if fertile_s >= today:
        reminders.append(Reminder(
            id=next_id(), type="fertile",
            title="Fertile window starting",
            body=f"Your fertile window opens {fertile_s.strftime('%B %d')} through {fertile_e.strftime('%B %d')}.",
            emoji="💚", priority="low",
            trigger_date=fertile_s.isoformat(),
            days_before=0, category="cycle", action_url="/dashboard"
        ))

    # ── Daily lifestyle reminders ────────────────────────────────────────────
    # Hydration (daily)
    for i in range(7):
        trigger = today + timedelta(days=i)
        reminders.append(Reminder(
            id=next_id(), type="hydration",
            title="Hydration check ☀️",
            body=_hydration_message(curr_phase, condition),
            emoji="💧", priority="low",
            trigger_date=trigger.isoformat(),
            days_before=0, category="lifestyle"
        ))

    # Exercise (every 2 days)
    for i in range(0, 7, 2):
        trigger = today + timedelta(days=i)
        reminders.append(Reminder(
            id=next_id(), type="exercise",
            title=f"{curr_phase.capitalize()} phase exercise",
            body=_exercise_message(curr_phase),
            emoji="🏃‍♀️", priority="low",
            trigger_date=trigger.isoformat(),
            days_before=0, category="lifestyle", action_url="/diet"
        ))

    # ── Supplement reminders ─────────────────────────────────────────────────
    sup_msg = _supplement_message(condition, curr_phase, pcos_risk)
    for i in range(7):
        trigger = today + timedelta(days=i)
        reminders.append(Reminder(
            id=next_id(), type="supplement",
            title="Daily supplements 💊",
            body=sup_msg,
            emoji="💊", priority="medium",
            trigger_date=trigger.isoformat(),
            days_before=0, category="health"
        ))

    # ── PCOS-specific reminders ──────────────────────────────────────────────
    if condition == "pcos" or pcos_risk in ("medium", "high"):
        reminders.append(Reminder(
            id=next_id(), type="insight",
            title="Spearmint tea reminder 🍃",
            body="Have 2–3 cups of spearmint tea today. Clinical studies show it reduces free androgen levels in PCOS.",
            emoji="🍵", priority="medium",
            trigger_date=today.isoformat(),
            days_before=0, category="pcos", action_url="/diet"
        ))
        reminders.append(Reminder(
            id=next_id(), type="insight",
            title="Blood sugar check-in 🩺",
            body="Keep meals low-GI today. Consistent insulin control is the most impactful lifestyle change for PCOS.",
            emoji="🩺", priority="medium",
            trigger_date=(today + timedelta(days=1)).isoformat(),
            days_before=0, category="pcos"
        ))

    # ── AI insight reminder ──────────────────────────────────────────────────
    reminders.append(Reminder(
        id=next_id(), type="insight",
        title="Log today's symptoms",
        body="Consistent symptom logging trains the AI to give you better, personalised insights. Takes 30 seconds!",
        emoji="📊", priority="low",
        trigger_date=today.isoformat(),
        days_before=0, category="health", action_url="/symptoms"
    ))
    reminders.append(Reminder(
        id=next_id(), type="insight",
        title="Check your diet plan",
        body=f"You're in the {curr_phase} phase — your personalised meal plan is ready!",
        emoji="🥗", priority="low",
        trigger_date=today.isoformat(),
        days_before=0, category="health", action_url="/diet"
    ))

    # ── Mood check-in ────────────────────────────────────────────────────────
    reminders.append(Reminder(
        id=next_id(), type="mood",
        title="Mood & wellbeing check-in",
        body=_mood_message(curr_phase),
        emoji="💜", priority="low",
        trigger_date=(today + timedelta(days=2)).isoformat(),
        days_before=0, category="health"
    ))

    # Sort by trigger date, then priority
    priority_order = {"high": 0, "medium": 1, "low": 2}
    sorted_rems = sorted(
        reminders,
        key=lambda r: (r.trigger_date, priority_order.get(r.priority, 2))
    )

    return [r.to_dict() for r in sorted_rems]


# ─────────────────────────────────────────────────────────────────────────────
# Phase-specific message helpers
# ─────────────────────────────────────────────────────────────────────────────

def _hydration_message(phase: str, condition: str) -> str:
    base = {"menstrual": "Extra hydration helps with cramp relief and bloating. Aim for 2.5–3 L today.",
            "follicular": "Stay hydrated to support rising estrogen and energy levels. 2.5 L minimum.",
            "ovulation":  "Hydration peaks in importance now. Cervical fluid quality depends on water intake. Aim 3 L.",
            "luteal":     "Dehydration worsens PMS symptoms. Herbal teas count — chamomile is especially soothing."}
    msg = base.get(phase, "Drink at least 8 glasses of water today.")
    if condition == "pcos": msg += " Spearmint and cinnamon teas are great PCOS-supportive choices."
    return msg


def _exercise_message(phase: str) -> str:
    return {"menstrual": "Gentle movement is best: restorative yoga, a short walk, or light stretching.",
            "follicular": "Great time to try something new or increase intensity — cardio, cycling, dancing!",
            "ovulation":  "Your strongest phase. Go for HIIT, heavy lifting, or team sports today.",
            "luteal":     "Moderate movement supports mood and reduces PMS. Try pilates, swimming, or brisk walking."
            }.get(phase, "30 minutes of movement today will benefit your hormonal health.")


def _supplement_message(condition: str, phase: str, pcos_risk: str) -> str:
    if condition == "pcos" or pcos_risk == "high":
        return "Take your Inositol (Myo + D-Chiro), Vitamin D3, and Magnesium. Best taken with food."
    base = {"menstrual": "Iron + Vitamin C, Magnesium glycinate, Omega-3 — take with breakfast.",
            "follicular": "B-complex, Zinc, and your Probiotic — take with food.",
            "ovulation":  "Vitamin D3, Omega-3, Antioxidant complex — take with your largest meal.",
            "luteal":     "Magnesium glycinate 400mg, Vitamin B6, Evening primrose — take in the evening."}
    return base.get(phase, "Take your daily supplements with food.")


def _mood_message(phase: str) -> str:
    return {"menstrual": "It's okay to feel low-energy or emotional. Be compassionate with yourself today.",
            "follicular": "You may be feeling optimistic and motivated — channel that energy creatively!",
            "ovulation":  "Feeling confident and social? This is your natural peak communication phase.",
            "luteal":     "Notice any irritability or anxiety? That's normal as progesterone falls. Journaling or meditation can help."
            }.get(phase, "How are you feeling today? Check in with yourself.")


# ─────────────────────────────────────────────────────────────────────────────
# Self-test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    from datetime import date
    sample_pred = {
        "predicted_next_start": (date.today() + timedelta(days=5)).isoformat(),
        "predicted_end":        (date.today() + timedelta(days=10)).isoformat(),
        "ovulation_date":       (date.today() + timedelta(days=-8)).isoformat(),
        "fertile_window_start": (date.today() + timedelta(days=-13)).isoformat(),
        "fertile_window_end":   (date.today() + timedelta(days=-7)).isoformat(),
        "current_phase": "luteal",
        "confidence": "high"
    }
    rems = generate_reminders(sample_pred, condition="pcos", pcos_risk="medium")
    print(f"Generated {len(rems)} reminders")
    for r in rems[:5]:
        print(f"  [{r['priority']:6}] {r['emoji']} {r['title']}")
