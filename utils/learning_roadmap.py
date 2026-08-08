from __future__ import annotations


def generate_roadmap(career: str) -> list[dict]:
    roadmap = [
        {"step": 1, "title": "Python Fundamentals", "difficulty": "Beginner", "time": "2 weeks", "status": "Completed", "resources": ["Python for Everybody", "Core syntax exercises"]},
        {"step": 2, "title": "SQL & Databases", "difficulty": "Beginner", "time": "3 weeks", "status": "Completed", "resources": ["SQLBolt", "Joins and subqueries"]},
        {"step": 3, "title": "Statistics", "difficulty": "Intermediate", "time": "4 weeks", "status": "In Progress", "resources": ["StatQuest", "Probability & distributions"]},
        {"step": 4, "title": "Machine Learning", "difficulty": "Intermediate", "time": "5 weeks", "status": "Upcoming", "resources": ["Hands-on ML", "Feature engineering"]},
        {"step": 5, "title": "Deep Learning", "difficulty": "Advanced", "time": "5 weeks", "status": "Upcoming", "resources": ["Deep Learning Specialization", "Neural networks"]},
        {"step": 6, "title": "TensorFlow", "difficulty": "Advanced", "time": "4 weeks", "status": "Upcoming", "resources": ["TensorFlow official guides", "Model deployment basics"]},
        {"step": 7, "title": "Real-world Projects", "difficulty": "Intermediate", "time": "4 weeks", "status": "Upcoming", "resources": ["Kaggle datasets", "Portfolio projects"]},
        {"step": 8, "title": "Portfolio & GitHub", "difficulty": "Beginner", "time": "2 weeks", "status": "Upcoming", "resources": ["GitHub repo hygiene", "Readme best practices"]},
        {"step": 9, "title": "Interview Preparation", "difficulty": "Intermediate", "time": "3 weeks", "status": "Upcoming", "resources": ["DS interview prep", "Mock interviews"]},
        {"step": 10, "title": "Job Applications", "difficulty": "Advanced", "time": "4 weeks", "status": "Upcoming", "resources": ["Resume tailoring", "Networking strategy"]},
    ]
    return roadmap
