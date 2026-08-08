from __future__ import annotations


def recommend_courses(missing_skills: list[str]) -> list[dict]:
    skills_map = {
        "tensorflow": {"title": "TensorFlow", "level": "Beginner → Intermediate", "time": "4 weeks", "priority": "High"},
        "deep learning": {"title": "Deep Learning", "level": "Intermediate", "time": "3 weeks", "priority": "High"},
        "docker": {"title": "Docker", "level": "Beginner", "time": "2 weeks", "priority": "Medium"},
        "aws": {"title": "AWS Cloud Basics", "level": "Beginner", "time": "2 weeks", "priority": "Medium"},
        "sql": {"title": "SQL for Data Analytics", "level": "Intermediate", "time": "3 weeks", "priority": "High"},
        "python": {"title": "Python for Data Science", "level": "Beginner", "time": "3 weeks", "priority": "High"},
    }

    courses = []
    for skill in missing_skills:
        if skill.lower() in skills_map:
            data = skills_map[skill.lower()]
            courses.append({**data, "skill": skill})
    if not courses:
        courses = [
            {"skill": "TensorFlow", "title": "TensorFlow", "level": "Beginner → Intermediate", "time": "4 weeks", "priority": "High"},
            {"skill": "Docker", "title": "Docker", "level": "Beginner", "time": "2 weeks", "priority": "Medium"},
            {"skill": "SQL", "title": "SQL", "level": "Intermediate", "time": "3 weeks", "priority": "High"},
        ]
    return courses[:4]
