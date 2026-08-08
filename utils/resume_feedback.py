from __future__ import annotations


def generate_feedback(result: dict, missing: list[str], ats_score: int) -> list[dict]:
    feedback = [
        {"priority": "High", "title": "Add measurable results to your project descriptions.", "status": "alert"},
        {"priority": "High", "title": "Improve your professional summary with keywords relevant to your target role.", "status": "alert"},
        {"priority": "Medium", "title": "Add GitHub links and portfolio evidence for your work.", "status": "warn"},
        {"priority": "Medium", "title": "Highlight your most relevant skills near the top of the resume.", "status": "warn"},
        {"priority": "Low", "title": "Consider adding cloud and deep-learning keywords to improve ATS relevance.", "status": "info"},
    ]
    if ats_score >= 80:
        feedback[0]["title"] = "Your resume is strong. Add a few measurable wins to stand out further."
    return feedback
