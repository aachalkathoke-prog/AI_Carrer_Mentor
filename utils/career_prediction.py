from __future__ import annotations


def predict_career(skills: list[str]) -> dict:
    skill_set = {skill.lower() for skill in skills}
    if {"python", "sql", "machine learning", "pandas"}.issubset(skill_set):
        return {
            "title": "Data Scientist",
            "match": 92,
            "summary": "Your Python, SQL, Pandas, and Machine Learning skills strongly align with Data Science roles.",
            "supporting_skills": ["Python", "SQL", "Pandas", "Machine Learning", "Statistics"],
        }
    if {"python", "java", "javascript"}.issubset(skill_set):
        return {
            "title": "Python Developer",
            "match": 89,
            "summary": "You show strong backend and programming fundamentals suitable for software engineering work.",
            "supporting_skills": ["Python", "JavaScript", "Flask", "Git", "Web Development"],
        }
    return {
        "title": "Data Analyst",
        "match": 84,
        "summary": "Your profile is a strong match for business analytics and insight-driven roles.",
        "supporting_skills": ["SQL", "Python", "Excel", "Statistics", "Power BI"],
    }
