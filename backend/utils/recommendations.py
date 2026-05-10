"""
backend/utils/recommendations.py
==================================
Hyper-personalised clinical recommendations.
Every sentence is generated from the patient's EXACT numbers — no two
patients with different inputs will receive the same report.

B.Tech Final Year Project (BTP) — CardioSense AI · 2026

KEY NAMING RULES (NEVER use Python dict method names as keys in Jinja2 data):
  USE 'points'    NOT 'items'   (dict.items is a built-in)
  USE 'text'      NOT 'values'  (dict.values is a built-in)
"""
from dataclasses import dataclass
import math


@dataclass
class Recommendation:
    icon: str
    title: str
    body: str
    priority: str  # "urgent" | "moderate" | "healthy"

    def to_dict(self) -> dict:
        return {"icon": self.icon, "title": self.title,
                "body": self.body, "priority": self.priority}


# ── Helper: compute max safe HR ───────────────────────────────────────────────

def _max_hr_target(age: int) -> tuple[int, int]:
    """Returns (low_target, high_target) bpm for moderate exercise."""
    max_hr = 220 - age
    return int(max_hr * 0.50), int(max_hr * 0.70)


def _bp_stage(bp: int) -> str:
    if bp >= 180: return "hypertensive crisis"
    if bp >= 160: return "Stage 2 hypertension"
    if bp >= 140: return "Stage 1 hypertension"
    if bp >= 130: return "elevated blood pressure"
    return "normal"


def _chol_category(chol: int) -> str:
    if chol >= 300: return "very high"
    if chol >= 240: return "high"
    if chol >= 200: return "borderline high"
    return "normal"


def _age_group(age: int) -> str:
    if age < 40: return "young adult"
    if age < 55: return "middle-aged"
    if age < 65: return "older adult"
    return "senior"


def _sex_label(sex: int) -> str:
    return "male" if sex == 1 else "female"


def _bmi_category(bmi: float) -> str:
    if bmi >= 40: return "severely obese (Class III)"
    if bmi >= 35: return "obese (Class II)"
    if bmi >= 30: return "obese (Class I)"
    if bmi >= 25: return "overweight"
    return "healthy weight"


# ── Quick recommendations (results page) ─────────────────────────────────────

def build_recommendations(inputs: dict, risk_tier: str) -> list[dict]:
    recs: list[Recommendation] = []
    high = risk_tier == "high"
    mid  = risk_tier in ("medium", "high")
    low  = risk_tier == "low"

    age      = int(inputs.get("age", 50))
    sex      = int(inputs.get("sex", 1))
    bp       = int(inputs.get("trestbps", 120))
    chol     = int(inputs.get("chol", 200))
    thalach  = int(inputs.get("thalach", 150))
    oldpeak  = float(inputs.get("oldpeak", 0))
    ca       = int(inputs.get("ca", 0))
    thal     = int(inputs.get("thal", 1))
    fbs      = int(inputs.get("fbs", 0))
    exang    = int(inputs.get("exang", 0))
    cp       = int(inputs.get("cp", 0))
    bmi      = inputs.get("bmi")
    restecg  = int(inputs.get("restecg", 0))

    hr_low, hr_high = _max_hr_target(age)
    age_grp  = _age_group(age)
    sex_lbl  = _sex_label(sex)
    bp_stage = _bp_stage(bp)
    chol_cat = _chol_category(chol)

    # ── Diet ──────────────────────────────────────────────────────────────────
    diet_body = (
        f"As a {age}-year-old {sex_lbl} with {chol_cat} cholesterol ({chol} mg/dL) "
        f"and {bp_stage} ({bp} mmHg), your diet is a primary intervention point. "
    )
    if chol >= 240:
        diet_body += "Eliminate full-fat dairy, red meat, and trans fats immediately. "
    if bp >= 140:
        diet_body += f"Reduce sodium to <1,500 mg/day (not just the standard 2,300 mg). "
    if fbs == 1:
        diet_body += "Avoid all refined carbohydrates and sugary drinks — your blood sugar is elevated. "
    diet_body += (
        "Focus on Mediterranean foods: oily fish 3×/week, 30 g nuts daily, "
        "5+ vegetable servings, olive oil as primary fat."
    )
    recs.append(Recommendation("🥗", "Personalised Diet Plan", diet_body,
                               "urgent" if high else "moderate" if mid else "healthy"))

    # ── Exercise ──────────────────────────────────────────────────────────────
    if high or exang == 1:
        ex_body = (
            f"Given your {risk_tier} risk profile at age {age}, do NOT exercise independently. "
            "Your maximum heart rate achieved was "
            f"{thalach} bpm — {'well below' if thalach < 130 else 'below'} the expected range. "
            "Enrol in supervised cardiac rehabilitation before any physical programme."
        )
        ex_priority = "urgent"
    else:
        ex_body = (
            f"As a {age_grp} {sex_lbl}, target 150 min/week of moderate exercise. "
            f"Your personalised heart rate zone is {hr_low}–{hr_high} bpm. "
            f"Your max HR of {thalach} bpm suggests "
            f"{'good' if thalach >= 150 else 'reduced'} cardiovascular reserve. "
        )
        if thalach < 120:
            ex_body += "Start with 10-min walks and build up gradually. "
        elif thalach < 150:
            ex_body += "Brisk walking and light cycling are appropriate starting points. "
        else:
            ex_body += "You can safely include moderate jogging or swimming. "
        ex_priority = "healthy" if low else "moderate"
    recs.append(Recommendation("🏃", "Exercise Prescription", ex_body, ex_priority))

    # ── Blood Pressure ────────────────────────────────────────────────────────
    if bp >= 130 or mid:
        bp_body = f"Your resting BP is {bp} mmHg ({bp_stage}). "
        if bp >= 180:
            bp_body += "THIS IS A HYPERTENSIVE CRISIS. Seek emergency care immediately. "
        elif bp >= 160:
            bp_body += (
                "Stage 2 hypertension requires immediate medication review. "
                "Do NOT delay — uncontrolled BP at this level causes organ damage. "
            )
        elif bp >= 140:
            bp_body += (
                "Stage 1 hypertension. Your physician should evaluate ACE inhibitors "
                "or ARBs alongside lifestyle changes. "
            )
        else:
            bp_body += "Elevated — address now before it progresses to hypertension. "
        bp_body += (
            f"For a {age_grp} {sex_lbl}, the target is <130/80 mmHg. "
            "Reduce sodium, increase potassium (bananas, spinach), exercise regularly."
        )
        recs.append(Recommendation("💊", f"Blood Pressure — {bp} mmHg", bp_body,
                                   "urgent" if bp >= 150 else "moderate"))

    # ── Cholesterol ───────────────────────────────────────────────────────────
    if chol >= 200 or mid:
        chol_body = (
            f"Your cholesterol is {chol} mg/dL ({chol_cat}). "
        )
        if chol >= 300:
            chol_body += (
                "This is dangerously elevated. High-intensity statin therapy (rosuvastatin 40 mg "
                "or atorvastatin 80 mg) is likely needed — discuss urgently with your doctor. "
            )
        elif chol >= 240:
            chol_body += (
                "This significantly increases your risk. Request LDL sub-fraction testing. "
                "If LDL > 160 mg/dL, statins are typically indicated. "
            )
        else:
            chol_body += "Dietary changes and plant sterols can bring this down without medication. "
        chol_body += (
            f"Target total cholesterol < 200 mg/dL, LDL < 100 mg/dL for a {sex_lbl} aged {age}."
        )
        recs.append(Recommendation("🔬", f"Cholesterol — {chol} mg/dL", chol_body,
                                   "urgent" if chol >= 280 else "moderate"))

    # ── Blood Sugar ───────────────────────────────────────────────────────────
    if fbs == 1:
        recs.append(Recommendation("🍬", "Elevated Fasting Blood Sugar",
            f"Your fasting blood sugar exceeds 120 mg/dL. For a {age_grp} {sex_lbl}, "
            "this warrants an HbA1c test to confirm pre-diabetes or Type 2 diabetes status. "
            "Diabetes and heart disease together dramatically increase mortality risk. "
            "Cut all sugar-sweetened drinks immediately, reduce refined carbs, "
            "and consider a referral to a diabetes educator.",
            "urgent"))

    # ── Chest Pain / Angina ───────────────────────────────────────────────────
    cp_labels = {0: "typical angina", 1: "atypical angina", 2: "non-anginal pain", 3: "asymptomatic"}
    if exang == 1 or cp in (0, 3) or high:
        angina_body = f"You reported {cp_labels.get(cp, 'chest pain')} "
        if exang == 1:
            angina_body += "with exercise-induced angina — this is a significant warning sign. "
        if cp == 3:
            angina_body += (
                "Asymptomatic presentation in high-risk patients can mask severe disease. "
            )
        angina_body += (
            "Immediate cardiology referral for stress ECG, echocardiogram, "
            "and possibly coronary CT angiography is strongly recommended."
        )
        recs.append(Recommendation("🏥", "Cardiac Symptom Review", angina_body, "urgent"))

    # ── ST Depression ─────────────────────────────────────────────────────────
    if oldpeak >= 1:
        st_body = f"ST depression of {oldpeak} mm detected. "
        if oldpeak >= 4:
            st_body += "Severe ischaemia likely — this requires emergency evaluation. "
        elif oldpeak >= 2:
            st_body += (
                "Significant ischaemia suggested. Nuclear myocardial perfusion imaging (MPI) "
                "is recommended to quantify ischaemic burden. "
            )
        else:
            st_body += "Mild ST changes — monitor closely and discuss with your cardiologist. "
        st_body += f"Combined with your other risk factors as a {age}-year-old, this needs formal investigation."
        recs.append(Recommendation("📉", f"ST Depression — {oldpeak} mm", st_body,
                                   "urgent" if oldpeak >= 2 else "moderate"))

    # ── Thalassemia ───────────────────────────────────────────────────────────
    if thal == 3:
        recs.append(Recommendation("🫀", "Reversible Perfusion Defect",
            "Your thalassemia result indicates a reversible perfusion defect — meaning "
            "areas of your heart muscle receive insufficient blood during stress but "
            "recover at rest. This pattern is associated with coronary artery stenosis. "
            "Coronary angiography or FFR-guided assessment is warranted to determine "
            "if stenting or bypass surgery (CABG) is appropriate.",
            "urgent"))
    elif thal == 2:
        recs.append(Recommendation("🫀", "Fixed Perfusion Defect",
            "A fixed thalassemia defect may indicate previous myocardial infarction or "
            "scarring. Cardiac MRI can help assess viability. Discuss with your cardiologist.",
            "moderate"))

    # ── Vessels ───────────────────────────────────────────────────────────────
    if ca >= 1:
        ca_body = f"{ca} major {'vessel' if ca == 1 else 'vessels'} highlighted on fluoroscopy. "
        if ca >= 3:
            ca_body += (
                "Three-vessel disease typically warrants CABG (bypass surgery) evaluation "
                "by a multidisciplinary Heart Team. This is a serious finding. "
            )
        elif ca == 2:
            ca_body += (
                "Two-vessel disease may be suitable for multi-vessel PCI (stenting). "
                "An interventional cardiologist referral is essential. "
            )
        else:
            ca_body += "Single-vessel disease may be managed with medication or single-vessel PCI. "
        ca_body += "Do not delay this referral."
        recs.append(Recommendation("🩺", f"Coronary Vessel Disease — {ca} Vessel(s)", ca_body,
                                   "urgent" if ca >= 2 else "moderate"))

    # ── ECG ───────────────────────────────────────────────────────────────────
    if restecg == 1:
        recs.append(Recommendation("📋", "ECG Abnormality",
            "ST-T wave abnormality on your resting ECG suggests myocardial ischaemia "
            "or strain. A 24-hour Holter monitor and repeat resting ECG are recommended. "
            "Inform your cardiologist of any palpitations or chest discomfort.",
            "moderate" if not high else "urgent"))
    elif restecg == 2:
        recs.append(Recommendation("📋", "Left Ventricular Hypertrophy",
            "LV hypertrophy on ECG indicates your heart muscle is thickened, "
            "often from chronic hypertension. Echocardiography to assess wall thickness "
            "and ejection fraction is recommended urgently.",
            "urgent" if high else "moderate"))

    # ── BMI ───────────────────────────────────────────────────────────────────
    if bmi:
        bmi = float(bmi)
        if bmi >= 25:
            bmi_cat = _bmi_category(bmi)
            bmi_body = (
                f"Your BMI of {bmi:.1f} kg/m² is classified as {bmi_cat}. "
            )
            if bmi >= 35:
                bmi_body += (
                    f"At age {age}, obesity at this level significantly worsens all your cardiac "
                    f"risk factors. A structured programme with a bariatric dietitian is recommended. "
                    "Even 5% weight loss reduces BP, cholesterol, and blood sugar meaningfully. "
                )
            elif bmi >= 30:
                bmi_body += (
                    f"Target BMI < 25 kg/m² — achieving this would reduce your cardiac risk "
                    "by approximately 35%. Start with a 500 kcal/day deficit through diet. "
                )
            else:
                bmi_body += "Even modest weight loss of 3-5 kg can improve your lipid profile and BP. "
            recs.append(Recommendation("⚖️", f"BMI {bmi:.1f} — {bmi_cat.title()}", bmi_body,
                                       "urgent" if bmi >= 35 else "moderate"))

    # ── Smoking & Alcohol ─────────────────────────────────────────────────────
    smoking_body = (
        f"For a {age_grp} {sex_lbl} with {risk_tier} cardiovascular risk: "
    )
    if high:
        smoking_body += (
            "smoking cessation is the single most important action you can take right now — "
            "it halves your cardiac risk within 12 months. Use varenicline (Champix) or "
            "combination NRT (patch + gum). "
        )
    else:
        smoking_body += (
            "if you smoke, quitting now prevents further arterial damage. "
            "NRT doubles quit success rates. "
        )
    smoking_body += "Limit alcohol to <14 units/week, with 2+ alcohol-free days."
    recs.append(Recommendation("🚭", "Smoking & Alcohol", smoking_body,
                               "urgent" if high else "moderate"))

    # ── Sleep & Stress ────────────────────────────────────────────────────────
    sleep_body = (
        f"As a {age_grp}, 7-9 hours of quality sleep is essential for cardiac recovery. "
    )
    if high:
        sleep_body += (
            "Chronic stress raises cortisol, driving hypertension and inflammation. "
            "Mindfulness-Based Stress Reduction (MBSR) has clinical evidence for "
            "reducing BP by 5-8 mmHg. Consider a referral. "
        )
    else:
        sleep_body += (
            "Poor sleep is an independent cardiac risk factor. "
            "Screen for sleep apnoea — it affects 30% of people with elevated BP. "
        )
    recs.append(Recommendation("😴", "Sleep & Stress Management", sleep_body,
                               "moderate" if mid else "healthy"))

    # ── Monitoring ────────────────────────────────────────────────────────────
    if not low:
        monitor_body = (
            f"Given your {risk_tier} risk profile at age {age}: "
            "Annual tests — fasting lipid panel, HbA1c, renal function, ECG, urine microalbumin. "
        )
        if bp >= 140:
            monitor_body += "BP monitoring: twice daily at home, log submitted to GP monthly. "
        if chol >= 240:
            monitor_body += "Lipid recheck: 6 weeks after starting statin therapy. "
        monitor_body += "Discuss 10-year ASCVD risk score with your doctor to guide statin/aspirin decisions."
        recs.append(Recommendation("📅", "Personalised Monitoring Plan", monitor_body, "moderate"))

    priority_order = {"urgent": 0, "moderate": 1, "healthy": 2}
    recs.sort(key=lambda r: priority_order[r.priority])
    return [r.to_dict() for r in recs]


# ── Full detail summary (for /summary page) ────────────────────────────────────

def build_detail_summary(inputs: dict, prediction_result: dict) -> dict:
    """
    Hyper-personalised action plan. Every item is generated from the
    patient's exact clinical numbers — no two different patients get the same report.
    """
    tier     = prediction_result["risk_tier"]
    prob     = prediction_result["ensemble_prob"]
    pred     = prediction_result["ensemble_pred"]
    best_mdl = prediction_result.get("best_model", {})
    high     = tier == "high"
    mid      = tier in ("medium", "high")
    low      = tier == "low"

    age     = int(inputs.get("age", 50))
    sex     = int(inputs.get("sex", 1))
    bp      = int(inputs.get("trestbps", 120))
    chol    = int(inputs.get("chol", 200))
    thalach = int(inputs.get("thalach", 150))
    oldpeak = float(inputs.get("oldpeak", 0))
    ca      = int(inputs.get("ca", 0))
    thal    = int(inputs.get("thal", 1))
    fbs     = int(inputs.get("fbs", 0))
    exang   = int(inputs.get("exang", 0))
    cp      = int(inputs.get("cp", 0))
    slope   = int(inputs.get("slope", 0))
    bmi     = inputs.get("bmi")
    restecg = int(inputs.get("restecg", 0))

    age_grp  = _age_group(age)
    sex_lbl  = _sex_label(sex)
    bp_stage = _bp_stage(bp)
    chol_cat = _chol_category(chol)
    hr_low, hr_high = _max_hr_target(age)

    cp_labels = {0: "typical angina", 1: "atypical angina",
                 2: "non-anginal chest pain", 3: "asymptomatic"}
    thal_labels = {1: "normal", 2: "fixed defect", 3: "reversible defect"}
    slope_labels = {0: "upsloping (favourable)", 1: "flat (borderline)",
                    2: "downsloping (concerning)"}

    # ── Patient profile sentence ───────────────────────────────────────────────
    profile_line = (
        f"{age}-year-old {sex_lbl} · BP {bp} mmHg ({bp_stage}) · "
        f"Cholesterol {chol} mg/dL ({chol_cat}) · Max HR {thalach} bpm · "
        f"ST depression {oldpeak} mm · {ca} vessel(s) · "
        f"Thalassemia: {thal_labels.get(thal, 'unknown')} · "
        f"ST slope: {slope_labels.get(slope, 'unknown')}"
    )

    # ── Immediate actions ──────────────────────────────────────────────────────
    if high:
        immediate_actions = [
            {"icon": "🚨",
             "text": f"As a {age}-year-old with {prob}% predicted risk, contact a cardiologist or attend an urgent cardiac clinic within 24-48 hours — do not wait."},
            {"icon": "💊",
             "text": f"Your BP of {bp} mmHg and cholesterol of {chol} mg/dL both require immediate medication review. Do not adjust any existing cardiac drugs without guidance."},
            {"icon": "🚫",
             "text": f"Avoid all strenuous activity. Your max HR of {thalach} bpm and ST depression of {oldpeak} mm indicate your heart is under stress."},
            {"icon": "📋",
             "text": "Write down all symptoms (chest tightness, breathlessness, dizziness) with timestamps and bring this log to your appointment."},
            {"icon": "📱",
             "text": "Share this report with a family member or trusted person so they are aware of your condition and can assist if needed."},
        ]
    elif mid:
        immediate_actions = [
            {"icon": "📞",
             "text": f"Book a GP appointment within 1-2 weeks. Your risk score of {prob}% warrants professional review — bring this full report."},
            {"icon": "📏",
             "text": f"Begin daily BP monitoring at home. Your current reading of {bp} mmHg ({bp_stage}) needs to be tracked over 2 weeks to confirm the pattern."},
            {"icon": "🥗",
             "text": f"Start the DASH diet this week. With cholesterol at {chol} mg/dL, dietary changes alone can reduce it by 10-20% within 6 weeks."},
            {"icon": "🏃",
             "text": f"Begin gentle walking — 20 minutes daily at a pace keeping your HR between {hr_low}-{hr_high} bpm. Build up gradually over 4 weeks."},
        ]
    else:
        immediate_actions = [
            {"icon": "✅",
             "text": f"Your risk score is {prob}% — reassuring. Schedule your annual cardiac check-up and share this report with your GP."},
            {"icon": "🏃",
             "text": f"Maintain your exercise routine targeting {hr_low}-{hr_high} bpm. Your max HR of {thalach} bpm indicates good cardiovascular fitness."},
            {"icon": "📊",
             "text": "Start a simple health log: weight, BP, and daily steps. Tracking trends is the best early-warning system."},
            {"icon": "🥗",
             "text": f"Your cholesterol of {chol} mg/dL is {'within range' if chol < 200 else 'borderline — maintain a heart-healthy diet'}."},
        ]

    # ── What TO DO (key = 'points') ────────────────────────────────────────────
    # Diet points — personalised to BP, cholesterol, blood sugar, BMI
    diet_points = [
        f"{'Strictly limit' if chol >= 240 else 'Reduce'} saturated fat — your cholesterol of {chol} mg/dL "
        f"is {chol_cat}. Avoid {'all' if chol >= 280 else 'most'} full-fat dairy, red meat, and tropical oils.",

        f"{'Aggressively reduce' if bp >= 140 else 'Reduce'} sodium to "
        f"{'<1,500' if bp >= 150 else '<2,000'} mg/day — your BP of {bp} mmHg is {bp_stage}.",

        "Eat oily fish (salmon, mackerel, sardines) 3× per week for omega-3 fatty acids "
        "— reduces triglycerides and inflammation.",

        f"Consume 30 g unsalted nuts daily (walnuts preferred for omega-3s). "
        f"Increase fibre to {'35' if chol >= 240 else '25'} g/day through oats, pulses, and vegetables.",
    ]
    if fbs == 1:
        diet_points.append(
            "Eliminate all sugar-sweetened beverages, white bread, and refined carbohydrates "
            "immediately — your fasting blood sugar is elevated above 120 mg/dL."
        )
    if bmi and float(bmi) >= 30:
        diet_points.append(
            f"Create a 500 kcal/day deficit to target gradual weight loss — "
            f"your BMI of {float(bmi):.1f} adds directly to your cardiac risk."
        )
    diet_points.append(
        "5+ portions of vegetables and fruit daily; focus on dark leafy greens "
        "(spinach, kale) for potassium which counteracts sodium's BP-raising effect."
    )

    # Exercise points — personalised to age, max HR, exang, risk tier
    if high or exang == 1:
        exercise_points = [
            "Do NOT begin any independent exercise programme until cleared by a cardiologist.",
            f"Your max HR of {thalach} bpm and {'exercise-induced angina' if exang == 1 else 'high risk profile'} "
            "require supervised cardiac rehabilitation before any physical activity.",
            "Ask your doctor for a referral to a supervised cardiac rehab programme — "
            "evidence shows it reduces mortality by 25% in high-risk patients.",
            "If approved, start with only 5-10 min of very slow walking on flat ground.",
        ]
    else:
        exercise_points = [
            f"Target 150 min/week of moderate aerobic exercise. "
            f"Your personalised heart rate zone: {hr_low}-{hr_high} bpm.",

            f"Your max HR of {thalach} bpm is "
            f"{'good — you can safely include brisk walking and cycling.' if thalach >= 150 else 'lower than expected for age ' + str(age) + ' — start gently with walking only.'}",

            "Add 2 sessions/week of resistance training once aerobic base is established — "
            "builds muscle which improves insulin sensitivity and reduces resting BP.",

            f"For a {age_grp} {sex_lbl}: yoga or tai chi 2×/week improves balance "
            "and reduces cortisol (a driver of hypertension).",
        ]
        if thalach < 120:
            exercise_points.append(
                "Given your very low max HR, begin with only 10 min walks and increase by "
                "5 min per week. Monitor symptoms carefully."
            )

    # Medical points — personalised to specific findings
    medical_points = [
        f"Priority test: Fasting lipid panel (LDL, HDL, triglycerides, ApoB) — "
        f"cholesterol of {chol} mg/dL needs sub-fraction analysis.",

        f"{'Urgent' if bp >= 150 else 'Schedule'}: 24-hour ambulatory BP monitoring to confirm "
        f"your resting BP of {bp} mmHg is persistent, not situational.",
    ]
    if fbs == 1:
        medical_points.append(
            "HbA1c blood test to screen for Type 2 diabetes — fasting sugar >120 mg/dL is a red flag."
        )
    if oldpeak >= 1:
        medical_points.append(
            f"ST depression of {oldpeak} mm: request nuclear myocardial perfusion imaging (MPI) "
            f"or stress echocardiography to assess ischaemic burden."
        )
    if ca >= 1:
        medical_points.append(
            f"{ca} vessel(s) visualised: discuss coronary angiography with an "
            "interventional cardiologist to assess stenosis severity."
        )
    if restecg in (1, 2):
        medical_points.append(
            f"{'ST-T wave abnormality' if restecg == 1 else 'LV hypertrophy'} on ECG: "
            "arrange echocardiogram to assess wall motion and ejection fraction."
        )
    medical_points.append(
        f"Discuss 10-year ASCVD risk score with your GP to determine statin and "
        "aspirin prophylaxis eligibility based on your full profile."
    )

    # Lifestyle points
    lifestyle_points = [
        f"Sleep: 7-9 hours nightly. Poor sleep raises BP by 8-10 mmHg — "
        f"directly worsening your {bp_stage}.",

        "Screen for obstructive sleep apnoea (OSA) — affects ~30% of people with "
        "elevated BP and directly increases cardiac risk.",

        "Mindfulness or deep breathing: 15 min daily. Proven to reduce BP by "
        "5-8 mmHg and lower cortisol over 8 weeks.",

        "Reduce prolonged sitting — walk 5 min every 45-60 min. Sedentary time "
        "is an independent cardiac risk factor even with regular exercise.",
    ]
    if bmi and float(bmi) >= 25:
        lifestyle_points.append(
            f"Weight monitoring: weigh weekly, same time, same conditions. "
            f"Target BMI <25 kg/m² from your current {float(bmi):.1f}."
        )
    lifestyle_points.append(
        "Limit alcohol: ≤14 units/week with ≥2 alcohol-free days. "
        "Each unit above this raises BP by ~1 mmHg."
    )

    actions_to_take = [
        {"category": "Diet",      "icon": "🥗", "points": diet_points},
        {"category": "Exercise",  "icon": "🏃", "points": exercise_points},
        {"category": "Medical",   "icon": "🏥", "points": medical_points},
        {"category": "Lifestyle", "icon": "🌿", "points": lifestyle_points},
    ]

    # ── What to AVOID (personalised) ──────────────────────────────────────────
    things_to_avoid = []

    if chol >= 200:
        things_to_avoid.append({
            "icon": "🧈",
            "text": f"Saturated fats — with cholesterol at {chol} mg/dL ({chol_cat}), "
                    "butter, ghee, full-fat cheese, coconut oil, and fatty cuts of meat "
                    f"will push this higher. {'Critical to eliminate entirely.' if chol >= 280 else 'Minimise strictly.'}"
        })

    if bp >= 130:
        things_to_avoid.append({
            "icon": "🧂",
            "text": f"High-sodium foods — your BP of {bp} mmHg ({bp_stage}) is salt-sensitive. "
                    "Avoid processed foods, canned soups, pickles, sauces, and fast food. "
                    f"{'Even one high-salt meal can spike BP by 10-15 mmHg.' if bp >= 150 else 'Read labels — anything over 600 mg sodium per serving is too high.'}"
        })

    things_to_avoid.append({
        "icon": "🍟",
        "text": "Deep-fried and ultra-processed foods — trans fats raise LDL, lower HDL, "
                "and cause endothelial inflammation, all of which accelerate atherosclerosis."
    })

    if fbs == 1:
        things_to_avoid.append({
            "icon": "🥤",
            "text": "Sugar-sweetened beverages and refined carbohydrates — "
                    "your fasting blood sugar is already elevated. Sodas, fruit juices, "
                    "white bread, pastries, and white rice cause dangerous blood sugar spikes."
        })
    else:
        things_to_avoid.append({
            "icon": "🥤",
            "text": "Excessive sugar and refined carbs — even without diabetes, "
                    "high glycaemic load raises triglycerides and promotes weight gain."
        })

    if high or exang == 1:
        things_to_avoid.append({
            "icon": "🏋️",
            "text": f"High-intensity exercise without medical clearance — "
                    f"your {'exercise-induced angina' if exang == 1 else str(prob) + '% risk score and ST depression of ' + str(oldpeak) + ' mm'} "
                    "make unsupervised vigorous exercise dangerous."
        })

    things_to_avoid.append({
        "icon": "🚬",
        "text": "Smoking and all nicotine products (including vaping) — "
                "carbon monoxide reduces oxygen delivery to heart muscle, "
                f"compounding your existing {'ischaemic' if oldpeak >= 2 else 'cardiovascular'} risk."
    })

    things_to_avoid.append({
        "icon": "🍺",
        "text": f"Alcohol above 14 units/week — each additional unit raises BP "
                f"~1 mmHg, worsening your {bp_stage}. Never binge drink."
    })

    things_to_avoid.append({
        "icon": "💊",
        "text": "NSAIDs (ibuprofen, naproxen) without medical advice — "
                "they raise BP and can worsen cardiac function, especially with hypertension."
    })

    things_to_avoid.append({
        "icon": "💤",
        "text": "Sleep deprivation — fewer than 6 hours per night raises BP, "
                "increases stress hormones, and impairs glucose metabolism, "
                "worsening all your identified risk factors simultaneously."
    })

    things_to_avoid.append({
        "icon": "😤",
        "text": "Unmanaged chronic stress — cortisol elevation drives hypertension, "
                "platelet aggregation, and inflammation. Without active stress management, "
                "lifestyle changes are partially negated."
    })

    # ── Follow-up timeline (personalised urgency) ──────────────────────────────
    if high:
        follow_up = [
            {"timeframe": "Within 24-48 hrs",
             "action": f"Contact cardiologist. Bring this report. Priority: BP {bp} mmHg, cholesterol {chol} mg/dL, {ca} vessel(s), ST depression {oldpeak} mm."},
            {"timeframe": "Within 1 week",
             "action": f"Resting 12-lead ECG, fasting blood panel (lipids, HbA1c, renal function), 24-hr ambulatory BP monitoring."},
            {"timeframe": "2-4 weeks",
             "action": f"Stress echocardiogram or nuclear MPI to assess ischaemic burden from ST depression of {oldpeak} mm."},
            {"timeframe": "1-3 months",
             "action": f"Coronary CT angiography {'— especially given ' + str(ca) + ' vessel(s) on fluoroscopy' if ca >= 1 else 'to assess coronary artery status'}."},
            {"timeframe": "Every 3 months",
             "action": "Cardiology review: medication titration, BP trend, lipid response to statin therapy, lifestyle audit."},
            {"timeframe": "Annually",
             "action": "Comprehensive cardiac risk reassessment including ASCVD score recalculation."},
        ]
    elif mid:
        follow_up = [
            {"timeframe": "Within 2 weeks",
             "action": f"GP appointment. Share this report. Key concerns: BP {bp} mmHg, cholesterol {chol} mg/dL, risk score {prob}%."},
            {"timeframe": "Within 1 month",
             "action": f"Fasting lipid panel, HbA1c{'(urgent — blood sugar elevated)' if fbs == 1 else ''}, ECG, 24-hr BP monitoring."},
            {"timeframe": "3 months",
             "action": "Follow-up: assess BP trend, LDL response to diet/medication, weight change, exercise tolerance."},
            {"timeframe": "6 months",
             "action": f"Cardiology referral if BP remains >{bp-10} mmHg or cholesterol >{chol-30} mg/dL despite lifestyle changes."},
            {"timeframe": "Annually",
             "action": "Full cardiac screening: lipids, HbA1c, renal function, ECG, BMI, ASCVD risk score."},
        ]
    else:
        follow_up = [
            {"timeframe": "Within 1 month",
             "action": f"Routine GP appointment. Share risk score of {prob}%. No urgent concerns but document baseline."},
            {"timeframe": "6 months",
             "action": f"Recheck BP {'(currently ' + str(bp) + ' mmHg — watch trend)' if bp >= 120 else ''} and cholesterol {'(' + str(chol) + ' mg/dL)' if chol >= 180 else ''}."},
            {"timeframe": "Annually",
             "action": "Full health check: fasting lipids, glucose, ECG, BMI, blood pressure. Recalculate ASCVD score."},
        ]

    # ── Warning signs ──────────────────────────────────────────────────────────
    warning_signs = [
        {"icon": "⚡",
         "sign": f"Chest pain, pressure, or tightness {'— especially important given your chest pain type: ' + {0:'typical angina', 1:'atypical angina', 2:'non-anginal', 3:'asymptomatic'}.get(cp, '') if cp in (0,1) else ''} at rest or during activity"},
        {"icon": "🫁", "sign": "Sudden unexplained shortness of breath — even at rest"},
        {"icon": "💫", "sign": "Dizziness, lightheadedness, or fainting — can indicate arrhythmia or severe hypotension"},
        {"icon": "💪", "sign": f"Pain radiating to left arm, jaw, neck, or back — classic MI warning signs {'(high risk in your profile)' if high else ''}"},
        {"icon": "❤️", "sign": f"Irregular or racing heartbeat {'— your ECG showed abnormality, making this more significant' if restecg in (1,2) else '(palpitations)'}"},
        {"icon": "🦵", "sign": "Sudden leg swelling, especially one-sided — may indicate DVT or heart failure"},
        {"icon": "🤢", "sign": f"Nausea, cold sweats, or extreme fatigue during minimal activity {'— given ST depression of ' + str(oldpeak) + ' mm, do not ignore this' if oldpeak >= 2 else ''}"},
    ]

    # ── Risk factors detected ──────────────────────────────────────────────────
    risk_factors = []
    if bp >= 130:
        risk_factors.append({"factor": "Blood Pressure", "value": f"{bp} mmHg ({bp_stage})",
                             "level": "high" if bp >= 160 else "moderate"})
    if chol >= 200:
        risk_factors.append({"factor": "Cholesterol", "value": f"{chol} mg/dL ({chol_cat})",
                             "level": "high" if chol >= 240 else "moderate"})
    if fbs == 1:
        risk_factors.append({"factor": "Fasting Blood Sugar", "value": "> 120 mg/dL", "level": "high"})
    if exang == 1:
        risk_factors.append({"factor": "Exercise Angina", "value": "Present", "level": "high"})
    if oldpeak >= 1:
        risk_factors.append({"factor": "ST Depression", "value": f"{oldpeak} mm",
                             "level": "high" if oldpeak >= 2 else "moderate"})
    if ca >= 1:
        risk_factors.append({"factor": "Coronary Vessels", "value": f"{ca} vessel(s) affected",
                             "level": "high" if ca >= 2 else "moderate"})
    if thal == 3:
        risk_factors.append({"factor": "Perfusion Defect", "value": "Reversible (Thalassemia)", "level": "high"})
    elif thal == 2:
        risk_factors.append({"factor": "Perfusion Defect", "value": "Fixed (Thalassemia)", "level": "moderate"})
    if bmi and float(bmi) >= 25:
        bmi_f = float(bmi)
        risk_factors.append({"factor": "BMI", "value": f"{bmi_f:.1f} kg/m² ({_bmi_category(bmi_f)})",
                             "level": "high" if bmi_f >= 30 else "moderate"})
    if age >= 55:
        risk_factors.append({"factor": "Age", "value": f"{age} years ({age_grp})", "level": "moderate"})
    if sex == 1:
        risk_factors.append({"factor": "Sex", "value": "Male (higher baseline risk)", "level": "low"})
    if restecg == 1:
        risk_factors.append({"factor": "Resting ECG", "value": "ST-T Wave Abnormality", "level": "moderate"})
    elif restecg == 2:
        risk_factors.append({"factor": "Resting ECG", "value": "LV Hypertrophy", "level": "high"})
    if thalach < 130:
        risk_factors.append({"factor": "Max Heart Rate", "value": f"{thalach} bpm (low)", "level": "moderate"})
    if slope == 2:
        risk_factors.append({"factor": "ST Slope", "value": "Downsloping (concerning)", "level": "high"})

    return {
        "risk_tier":         tier,
        "probability":       prob,
        "prediction":        pred,
        "best_model":        best_mdl,
        "profile_line":      profile_line,
        "immediate_actions": immediate_actions,
        "actions_to_take":   actions_to_take,
        "things_to_avoid":   things_to_avoid,
        "follow_up":         follow_up,
        "warning_signs":     warning_signs,
        "risk_factors":      risk_factors,
        "recommendations":   build_recommendations(inputs, tier),
        # raw inputs for template display
        "patient_age":       age,
        "patient_sex":       sex_lbl,
        "patient_bp":        bp,
        "patient_chol":      chol,
        "patient_hr":        thalach,
    }
