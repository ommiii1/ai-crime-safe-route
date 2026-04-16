"""Risk scoring and classification service."""


def classify_risk(score: float) -> str:
    """Classify a risk score (0-100) into a risk level."""
    if score < 33:
        return "low"
    elif score < 66:
        return "medium"
    else:
        return "high"


def get_risk_color(level: str) -> str:
    """Get the display color for a risk level."""
    colors = {
        "low": "#10b981",
        "medium": "#f59e0b",
        "high": "#ef4444"
    }
    return colors.get(level, "#6b7280")


def severity_to_risk(severity: int) -> str:
    """Convert a severity score (1-5) to risk level."""
    if severity <= 2:
        return "low"
    elif severity <= 3:
        return "medium"
    else:
        return "high"
