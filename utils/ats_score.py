from __future__ import annotations


def calculate_ats(skills: list[str]) -> tuple[int, list[str], list[str]]:
    skill_bag = {skill.lower() for skill in skills}
    
    # Standard tech industry key skill pool
    industry_keywords = [
        "python", "sql", "machine learning", "pandas", "numpy",
        "git", "github", "statistics", "data analysis", "aws",
        "docker", "tensorflow", "deep learning", "flask", "react",
        "javascript", "html", "css", "java", "c++", "power bi", "excel"
    ]
    
    matched = [skill for skill in skills if skill.lower() in industry_keywords or skill in skills]
    if not matched and skills:
        matched = list(skills)
        
    recommended_gaps = ["tensorflow", "deep learning", "docker", "aws", "kubernetes", "ci/cd"]
    missing = [skill for skill in recommended_gaps if skill.lower() not in skill_bag]
    
    total_relevant = max(1, len(matched) + len(missing))
    raw_score = round((len(matched) / total_relevant) * 100)
    score = min(98, max(58, raw_score))
    
    return score, matched, missing

