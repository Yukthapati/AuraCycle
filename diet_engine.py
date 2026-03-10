"""
AuraCycle — Advanced Rule-Based Diet Recommendation Engine
Inputs : condition (normal/pcos/pcod), bmi, period_phase, cycle_day, age
Output : structured daily meal plan with nutritional rationale
"""

from __future__ import annotations
from dataclasses import dataclass, field, asdict
from typing import Optional
import json

# ─────────────────────────────────────────────────────────────────────────────
# Data structures
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class MealPlan:
    condition:       str
    bmi_category:    str
    phase:           str
    cycle_day:       int
    breakfast:       str
    lunch:           str
    dinner:          str
    snacks:          str
    hydration:       str
    supplements:     str
    foods_to_avoid:  str
    calories:        int
    protein_g:       int
    carbs_g:         int
    fat_g:           int
    glycemic_focus:  bool
    iron_focus:      bool
    rationale:       str
    tips:            list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

# ─────────────────────────────────────────────────────────────────────────────
# BMI classifier
# ─────────────────────────────────────────────────────────────────────────────

def classify_bmi(bmi: float) -> str:
    if bmi < 18.5: return "underweight"
    if bmi < 25.0: return "normal"
    if bmi < 30.0: return "overweight"
    return "obese"

# ─────────────────────────────────────────────────────────────────────────────
# Phase resolver
# ─────────────────────────────────────────────────────────────────────────────

def resolve_phase(cycle_day: int, cycle_length: int = 28, phase_override: str | None = None) -> str:
    if phase_override and phase_override in ("menstrual","follicular","ovulation","luteal"):
        return phase_override
    if cycle_day <= 5:                           return "menstrual"
    if cycle_day <= cycle_length // 2 - 1:      return "follicular"
    if cycle_day <= cycle_length // 2 + 2:      return "ovulation"
    return "luteal"

# ─────────────────────────────────────────────────────────────────────────────
# Meal databases — Normal condition
# ─────────────────────────────────────────────────────────────────────────────

_NORMAL: dict[str, dict] = {
    "menstrual": {
        "breakfast":  "Warm steel-cut oats with ground flaxseed, sliced banana, a handful of pumpkin seeds, and a cup of ginger-turmeric tea",
        "lunch":      "Lentil & spinach soup with whole-grain sourdough, roasted beetroot salad drizzled with lemon-olive oil dressing",
        "dinner":     "Pan-seared salmon fillet with steamed broccoli, mashed sweet potato with a knob of butter, and a side of kimchi",
        "snacks":     "Dark chocolate (≥70%) with walnuts · Warm turmeric golden milk · A medjool date",
        "hydration":  "2.5 L water; warm raspberry-leaf herbal tea x2; avoid caffeine",
        "supplements":"Iron (with Vitamin C for absorption) · Magnesium glycinate 300 mg · Omega-3 1000 mg",
        "avoid":      "Alcohol · High-sodium processed foods · Excessive caffeine · Refined sugar",
        "calories": 1850, "protein": 75, "carbs": 220, "fat": 65,
        "glycemic": False, "iron": True,
        "rationale": "Menstrual phase demands iron replenishment and anti-inflammatory support. Magnesium eases cramps; omega-3s from salmon reduce prostaglandin-driven pain.",
        "tips": [
            "Eat iron-rich foods alongside Vitamin C (e.g., lemon juice on spinach) for 3× better absorption.",
            "Warm foods and ginger tea soothe cramping. Avoid cold drinks.",
            "Dark chocolate provides magnesium and serotonin precursors for mood support."
        ]
    },
    "follicular": {
        "breakfast":  "Greek yogurt parfait with mixed berries, chia seeds, honey, and granola; green smoothie on the side",
        "lunch":      "Quinoa & chickpea power bowl with cucumber, cherry tomatoes, avocado, edamame, and tahini-lemon dressing",
        "dinner":     "Stir-fried tempeh with rainbow vegetables (bell pepper, snap peas, bok choy), brown rice, sesame-ginger sauce",
        "snacks":     "Apple with almond butter · Mixed seeds (sunflower, sesame) · Kombucha",
        "hydration":  "2.5 L water; green tea x2; coconut water post-exercise",
        "supplements":"B-complex · Zinc 15 mg · Probiotic",
        "avoid":      "Heavy fried foods · Excessive red meat · Refined flour",
        "calories": 1950, "protein": 80, "carbs": 240, "fat": 60,
        "glycemic": False, "iron": False,
        "rationale": "Rising estrogen supports energy and mood. Fermented foods (yogurt, kombucha, tempeh) support gut microbiome for healthy estrogen metabolism.",
        "tips": [
            "This is your highest-energy phase — ideal for starting new habits, intense workouts.",
            "Fermented foods help your liver clear excess estrogen via the gut.",
            "Seeds (sunflower/sesame) contain phytoestrogens that gently support estrogen rise."
        ]
    },
    "ovulation": {
        "breakfast":  "Avocado toast on seeded whole-grain bread with 2 poached eggs, micro-greens, chili flakes, and a squeeze of lemon",
        "lunch":      "Large mixed salad: grilled chicken, walnuts, pomegranate seeds, spinach, radicchio, red onion, balsamic vinaigrette",
        "dinner":     "Baked wild cod with roasted asparagus, garlic lemon butter, barley pilaf, and steamed kale",
        "snacks":     "Fresh fruit salad (kiwi, papaya, mango) · Hummus with rainbow veggie sticks",
        "hydration":  "3.0 L water; spearmint tea x2; fresh fruit-infused water",
        "supplements":"Vitamin D3 2000 IU · Omega-3 · Antioxidant complex",
        "avoid":      "Trans fats · Excessive alcohol · Processed snacks",
        "calories": 2000, "protein": 85, "carbs": 245, "fat": 65,
        "glycemic": False, "iron": False,
        "rationale": "Peak metabolic rate and LH surge. Antioxidants protect egg quality; zinc from seeds supports progesterone production post-ovulation.",
        "tips": [
            "This is your most energetic, social phase. Enjoy your most vigorous workouts.",
            "Antioxidant-rich foods (berries, kiwi, pomegranate) protect against oxidative stress.",
            "Zinc from pumpkin seeds supports the corpus luteum after ovulation."
        ]
    },
    "luteal": {
        "breakfast":  "Whole-grain buckwheat pancakes with pumpkin-seed butter, sliced pear, cinnamon, and a drizzle of raw honey",
        "lunch":      "Turkey & roasted root vegetable wrap (sweet potato, parsnip, red onion) with baby spinach in a whole-wheat tortilla",
        "dinner":     "Slow-cooked beef or lentil stew with carrots, celery, leeks, and whole-grain crusty bread",
        "snacks":     "Pumpkin seeds · Medjool dates with tahini · Chamomile tea",
        "hydration":  "2.5 L water; chamomile tea x2; reduce caffeine gradually",
        "supplements":"Magnesium glycinate 400 mg · Vitamin B6 50 mg · Evening primrose oil",
        "avoid":      "Caffeine (worsens anxiety/breast tenderness) · Alcohol · Salty snacks (bloating) · Refined sugar",
        "calories": 2100, "protein": 80, "carbs": 255, "fat": 70,
        "glycemic": False, "iron": False,
        "rationale": "Progesterone peaks then falls. Magnesium and B6 are clinically proven to reduce PMS. Complex carbs stabilise serotonin and reduce mood swings.",
        "tips": [
            "Craving carbs? Go for complex ones — oats, sweet potato, brown rice.",
            "Magnesium is your PMS best friend: relieves cramps, bloating, and mood swings.",
            "Reduce salt to prevent water retention and bloating in the final days."
        ]
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# Meal databases — PCOS/PCOD condition
# ─────────────────────────────────────────────────────────────────────────────

_PCOS: dict[str, dict] = {
    "menstrual": {
        "breakfast":  "Veggie egg-white omelette (spinach, mushrooms, bell pepper) + ½ avocado + spearmint green tea",
        "lunch":      "Cauliflower 'rice' bowl: grilled chicken thighs, roasted courgette, cherry tomatoes, olive oil + lemon",
        "dinner":     "Baked salmon with roasted Brussels sprouts, mashed cauliflower with ghee, sauerkraut on the side",
        "snacks":     "Celery with almond butter · 1 handful blueberries · Spearmint tea",
        "hydration":  "3.0 L water; spearmint tea x3 (shown to reduce androgens); avoid sugary drinks",
        "supplements":"Inositol (Myo + D-Chiro 40:1) 4 g · NAC 600 mg · Magnesium 300 mg",
        "avoid":      "White flour, white rice, sugar, fruit juice, alcohol, dairy in excess",
        "calories": 1600, "protein": 90, "carbs": 140, "fat": 65,
        "glycemic": True, "iron": True,
        "rationale": "Low-GI, anti-inflammatory focus during menstruation. Spearmint tea lowers free testosterone. Inositol improves insulin sensitivity — a root cause of PCOS.",
        "tips": [
            "Spearmint tea (3 cups/day) is backed by RCTs to reduce androgen levels.",
            "Keep net carbs under 100 g/day to lower insulin spikes which drive PCOS.",
            "Iron replenishment is critical; pair with Vitamin C, not dairy (dairy blocks absorption)."
        ]
    },
    "follicular": {
        "breakfast":  "PCOS Smoothie: frozen cauliflower, spinach, half green apple, flaxseed meal, almond milk, vanilla protein powder",
        "lunch":      "Mixed-bean salad (black beans, kidney beans, chickpeas) with olive oil, lemon, fresh herbs, and crumbled feta",
        "dinner":     "Turkey meatballs (almond-flour binder) in tomato-herb sauce over zucchini noodles + side salad",
        "snacks":     "12 raw almonds + 1 Brazil nut · Cucumber with tzatziki · Cinnamon herbal tea",
        "hydration":  "3.0 L water; spearmint tea x2; cinnamon-infused water",
        "supplements":"Inositol 4 g · Chromium 200 mcg · Vitamin D3 4000 IU (commonly deficient in PCOS)",
        "avoid":      "Sugary yogurt, flavoured oat packets, fruit juice, corn syrup",
        "calories": 1700, "protein": 95, "carbs": 150, "fat": 68,
        "glycemic": True, "iron": False,
        "rationale": "Beans and legumes provide slow-release carbohydrates that prevent insulin spikes. Cinnamon improves insulin receptor sensitivity. Brazil nuts provide selenium for thyroid health.",
        "tips": [
            "Add cinnamon to everything — it measurably reduces fasting insulin.",
            "1 Brazil nut/day provides selenium, which is often low in PCOS women.",
            "Lean protein at every meal prevents blood sugar swings that worsen androgen levels."
        ]
    },
    "ovulation": {
        "breakfast":  "Chia pudding: 3 tbsp chia in coconut milk overnight, topped with mango, walnuts, and 1 tsp raw cacao",
        "lunch":      "Grilled mackerel on a bed of rocket, capers, sliced fennel, and orange segments; olive oil dressing",
        "dinner":     "Turmeric chicken curry with cauliflower rice, wilted spinach with garlic, pickled red onion",
        "snacks":     "Hard-boiled egg + celery · Small apple with cinnamon · Spearmint-chamomile tea",
        "hydration":  "3.0 L water; spearmint tea x2; anti-inflammatory golden milk (turmeric + black pepper + almond milk)",
        "supplements":"Inositol 4 g · CoQ10 200 mg · Omega-3 2000 mg",
        "avoid":      "Soy milk, processed meats, alcohol, refined carbs",
        "calories": 1750, "protein": 95, "carbs": 145, "fat": 72,
        "glycemic": True, "iron": False,
        "rationale": "CoQ10 supports mitochondrial health in follicles. Omega-3 from mackerel reduces chronic low-grade inflammation core to PCOS. Turmeric's curcumin is a potent anti-inflammatory.",
        "tips": [
            "CoQ10 improves egg quality and mitochondrial energy — especially important with PCOS.",
            "Fatty fish 3×/week reduces inflammation markers and improves insulin sensitivity.",
            "Fennel is a natural phytoestrogen that can gently modulate hormone balance."
        ]
    },
    "luteal": {
        "breakfast":  "Overnight oats: rolled oats + almond milk + chia + pumpkin seeds + cinnamon + stevia; topped with walnuts",
        "lunch":      "Lentil & roasted pumpkin soup, topped with pumpkin seeds and a swirl of natural yogurt",
        "dinner":     "Grilled tuna steak with steamed broccoli, mashed sweet potato (small portion), garlic wilted kale",
        "snacks":     "Pumpkin seeds · 1 square 85% dark chocolate · Spearmint or chamomile tea",
        "hydration":  "3.0 L water; spearmint tea x2; reduce caffeine to avoid cortisol spikes",
        "supplements":"Inositol 4 g · Magnesium glycinate 400 mg · Vitex (agnus castus) 400 mg",
        "avoid":      "Caffeine, alcohol, salty snacks, high-sugar foods, dairy excess",
        "calories": 1800, "protein": 90, "carbs": 155, "fat": 70,
        "glycemic": True, "iron": False,
        "rationale": "Vitex (chasteberry) supports progesterone relative to estrogen in the luteal phase. Magnesium reduces PCOS-related PMS. Low-GI throughout prevents the insulin cycles that worsen PCOS symptoms.",
        "tips": [
            "Vitex works best taken consistently for 3+ months for progesterone support.",
            "Keep pumpkin seeds as your go-to snack — they are rich in zinc, magnesium, and omega-6.",
            "Sweet potato (small portion) provides resistant starch that feeds beneficial gut bacteria."
        ]
    }
}

# ─────────────────────────────────────────────────────────────────────────────
# BMI-based calorie adjustments
# ─────────────────────────────────────────────────────────────────────────────

_BMI_CALORIE_DELTA = {
    "underweight": +250,
    "normal":        0,
    "overweight":  -200,
    "obese":       -350,
}

_BMI_MACROS_NOTE = {
    "underweight": "Increase healthy fats (avocado, nuts, olive oil) and add a protein shake. Priority: caloric density.",
    "normal":      "Maintain current balance. Focus on nutrient timing around your phase.",
    "overweight":  "Reduce refined carbohydrate portions. Increase fibre and lean protein at each meal.",
    "obese":       "Portion control and consistent low-GI eating are critical. Consult a registered dietitian.",
}

# ─────────────────────────────────────────────────────────────────────────────
# Main recommendation function
# ─────────────────────────────────────────────────────────────────────────────

def get_diet_recommendation(
    condition:      str   = "normal",   # normal | pcos | pcod
    bmi:            float = 22.0,
    cycle_day:      int   = 1,
    cycle_length:   int   = 28,
    phase_override: str | None = None,
    age:            int   = 27
) -> dict:
    """
    Returns a fully structured daily meal plan dict.

    >>> plan = get_diet_recommendation(condition='pcos', bmi=26.5, cycle_day=3)
    >>> plan['phase']
    'menstrual'
    >>> plan['glycemic_focus']
    True
    """
    condition    = condition.lower().strip()
    if condition == "pcod":
        condition = "pcos"   # treat identically

    phase      = resolve_phase(cycle_day, cycle_length, phase_override)
    bmi_cat    = classify_bmi(bmi)
    db         = _PCOS if condition == "pcos" else _NORMAL
    base       = db[phase]

    cal_adj    = _BMI_CALORIE_DELTA.get(bmi_cat, 0)
    bmi_note   = _BMI_MACROS_NOTE.get(bmi_cat, "")

    tips = list(base["tips"])
    if bmi_note:
        tips.append(f"BMI note ({bmi_cat}): {bmi_note}")
    if age >= 35:
        tips.append("After 35, prioritise calcium (dairy/fortified plant milk) and Vitamin D for bone density.")
    if age < 22:
        tips.append("Still growing — ensure adequate calcium, zinc, and iron for development.")

    plan = MealPlan(
        condition=condition,
        bmi_category=bmi_cat,
        phase=phase,
        cycle_day=cycle_day,
        breakfast=base["breakfast"],
        lunch=base["lunch"],
        dinner=base["dinner"],
        snacks=base["snacks"],
        hydration=base["hydration"],
        supplements=base["supplements"],
        foods_to_avoid=base["avoid"],
        calories=base["calories"] + cal_adj,
        protein_g=base["protein"],
        carbs_g=base["carbs"],
        fat_g=base["fat"],
        glycemic_focus=base["glycemic"],
        iron_focus=base["iron"],
        rationale=base["rationale"],
        tips=tips
    )
    return plan.to_dict()


# ─────────────────────────────────────────────────────────────────────────────
# Week planner — returns 7-day rolling plan
# ─────────────────────────────────────────────────────────────────────────────

def get_weekly_plan(
    condition:    str   = "normal",
    bmi:          float = 22.0,
    start_cycle_day: int = 1,
    cycle_length: int   = 28,
    age:          int   = 27
) -> list[dict]:
    """Generate a 7-day meal plan starting from start_cycle_day."""
    return [
        get_diet_recommendation(
            condition=condition, bmi=bmi,
            cycle_day=((start_cycle_day - 1 + i) % cycle_length) + 1,
            cycle_length=cycle_length, age=age
        )
        for i in range(7)
    ]


# ─────────────────────────────────────────────────────────────────────────────
# Hormone-balancing food index
# ─────────────────────────────────────────────────────────────────────────────

HORMONE_FOODS = {
    "Estrogen support":     ["flaxseed","soy (moderate)","sesame seeds","sunflower seeds","chickpeas","berries"],
    "Progesterone support": ["pumpkin seeds","walnuts","beans","leafy greens","cruciferous veg","vitamin B6 foods"],
    "Androgen reduction":   ["spearmint tea","flaxseed","saw palmetto","green tea","broccoli","zinc foods"],
    "Insulin sensitivity":  ["cinnamon","ACV","chromium-rich foods","bitter melon","resistant starch","legumes"],
    "Anti-inflammatory":    ["turmeric+black pepper","fatty fish","ginger","blueberries","olive oil","dark leafy greens"],
    "Iron replenishment":   ["red meat (lean)","lentils","spinach","pumpkin seeds","tofu","fortified cereals"],
    "Thyroid support":      ["Brazil nuts (selenium)","iodine-rich foods","tyrosine foods","zinc","iron"],
    "Gut / microbiome":     ["kefir","sauerkraut","kimchi","kombucha","miso","tempeh","diverse fibre"],
}

def get_hormone_foods() -> dict:
    return HORMONE_FOODS


# ─────────────────────────────────────────────────────────────────────────────
# Self-test
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import pprint
    print("=== NORMAL | Menstrual | BMI 22 ===")
    pprint.pprint(get_diet_recommendation("normal", 22.0, cycle_day=2))
    print("\n=== PCOS | Follicular | BMI 27 ===")
    pprint.pprint(get_diet_recommendation("pcos", 27.0, cycle_day=8))
    print("\n=== Weekly plan (PCOS, starting day 1) ===")
    week = get_weekly_plan("pcos", 26.0, start_cycle_day=1)
    for d in week:
        print(f"  Day {d['cycle_day']:2d} | {d['phase']:12s} | {d['calories']} kcal | GI focus: {d['glycemic_focus']}")
