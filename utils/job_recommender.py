from __future__ import annotations


def recommend_jobs(career: str) -> list[dict]:
    roles = [
        {"title": "Junior Data Scientist", "match": 92, "skills": ["Python", "SQL", "Machine Learning"], "missing": ["TensorFlow"], "experience": "Entry level"},
        {"title": "Data Analyst", "match": 87, "skills": ["SQL", "Python", "Statistics"], "missing": ["Dashboarding"], "experience": "Entry level"},
        {"title": "Machine Learning Intern", "match": 84, "skills": ["Python", "Pandas", "ML"], "missing": ["Deep Learning"], "experience": "Internship"},
        {"title": "Python Developer", "match": 78, "skills": ["Python", "Flask", "Git"], "missing": ["AWS"], "experience": "Junior"},
    ]
    if career == "Data Scientist":
        return roles[:3]
    return roles
