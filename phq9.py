PHQ9_QUESTIONS = [
    "Little interest or pleasure in doing things",
    "Feeling down, depressed, or hopeless",
    "Trouble falling or staying asleep, or sleeping too much",
    "Feeling tired or having little energy",
    "Poor appetite or overeating",
    "Feeling bad about yourself — or that you are a failure or have let yourself or your family down",
    "Trouble concentrating on things, such as reading the newspaper or watching television",
    "Moving or speaking so slowly that other people could have noticed — or being so fidgety or restless that you have been moving around a lot more than usual",
    "Thoughts that you would be better off dead, or thoughts of hurting yourself in some way",
]

GAD7_QUESTIONS = [
    "Feeling nervous, anxious, or on edge",
    "Not being able to stop or control worrying",
    "Worrying too much about different things",
    "Trouble relaxing",
    "Being so restless that it is hard to sit still",
    "Becoming easily annoyed or irritable",
    "Feeling afraid as if something awful might happen",
]

FUNCTIONAL_QUESTION = (
    "How difficult have these problems made it for you to do your work, take care of things at home, "
    "or get along with other people?"
)

FUNCTIONAL_OPTIONS = [
    (0, "Not difficult at all"),
    (1, "Somewhat difficult"),
    (2, "Very difficult"),
    (3, "Extremely difficult"),
]

ANSWER_OPTIONS = [
    (0, "Not at all"),
    (1, "Several days"),
    (2, "More than half the days"),
    (3, "Nearly every day"),
]

SLEEP_OPTIONS = ["Less than 4 hours", "4–6 hours", "6–8 hours", "More than 8 hours"]
ACTIVITY_OPTIONS = ["None", "Light (walking occasionally)", "Moderate (3× per week)", "Regular (5+ times/week)"]
SUPPORT_OPTIONS = ["Strong (family/friends available)", "Moderate", "Limited", "None / isolated"]
LIFE_EVENT_OPTIONS = [
    "None",
    "Bereavement / loss of loved one",
    "Job loss or financial stress",
    "Divorce or separation",
    "Serious medical diagnosis",
    "Domestic violence or abuse",
    "Other significant stressor",
]
SUBSTANCE_OPTIONS = ["None", "Tobacco / smoking", "Alcohol", "Other substances", "Multiple substances"]

SEVERITY_KEYS = ["minimal", "mild", "moderate", "moderately_severe", "severe"]
SEVERITY_DISPLAY = {
    "minimal": "Minimal",
    "mild": "Mild",
    "moderate": "Moderate",
    "moderately_severe": "Moderately Severe",
    "severe": "Severe",
}

SEVERITY_BADGE = {
    "minimal":           "bg-green-100 text-green-800",
    "mild":              "bg-yellow-100 text-yellow-800",
    "moderate":          "bg-orange-100 text-orange-800",
    "moderately_severe": "bg-red-100 text-red-800",
    "severe":            "bg-red-200 text-red-900 font-semibold",
}

GAD7_SEVERITY_DISPLAY = {
    "minimal": "Minimal Anxiety",
    "mild": "Mild Anxiety",
    "moderate": "Moderate Anxiety",
    "severe": "Severe Anxiety",
}

GAD7_SEVERITY_BADGE = {
    "minimal": "bg-green-100 text-green-800",
    "mild":    "bg-yellow-100 text-yellow-800",
    "moderate":"bg-orange-100 text-orange-800",
    "severe":  "bg-red-200 text-red-900 font-semibold",
}


def compute_severity(total: int) -> str:
    if total <= 4:
        return "minimal"
    elif total <= 9:
        return "mild"
    elif total <= 14:
        return "moderate"
    elif total <= 19:
        return "moderately_severe"
    else:
        return "severe"


def compute_gad7_severity(total: int) -> str:
    if total <= 4:
        return "minimal"
    elif total <= 9:
        return "mild"
    elif total <= 14:
        return "moderate"
    else:
        return "severe"


def needs_alert(total: int, q9: int) -> list:
    alerts = []
    if q9 > 0:
        alerts.append({
            "type": "suicidal_ideation",
            "message": f"Patient endorsed suicidal ideation (Q9 score: {q9}). Immediate review required.",
        })
    if total >= 15 and q9 == 0:
        severity = compute_severity(total)
        alerts.append({
            "type": "high_score",
            "message": f"PHQ-9 score {total} ({SEVERITY_DISPLAY[severity]}). Clinician review required.",
        })
    return alerts


def haversine_km(lat1, lon1, lat2, lon2):
    """Return distance in km between two GPS coordinates."""
    import math
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon/2)**2
    return R * 2 * math.asin(math.sqrt(a))
