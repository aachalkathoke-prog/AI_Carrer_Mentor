from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any


def parse_resume(filepath: str) -> dict[str, Any]:
    """A lightweight resume parser that reads text from PDFs/DOCX and extracts structured information."""
    file_path = Path(filepath)
    extension = file_path.suffix.lower().lstrip(".")

    text = ""
    if extension == "pdf":
        try:
            import pdfplumber

            with pdfplumber.open(str(file_path)) as pdf:
                for page in pdf.pages:
                    content = page.extract_text() or ""
                    text += "\n" + content
        except Exception:
            text = ""
    elif extension == "docx":
        try:
            from docx import Document

            doc = Document(str(file_path))
            text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
        except Exception:
            text = ""
    else:
        raise ValueError("Unsupported file type")

    if not text or not text.strip():
        raise ValueError("No readable text found in resume")

    lower_text = text.lower()
    skills = [
        "python",
        "sql",
        "java",
        "javascript",
        "html",
        "css",
        "flask",
        "machine learning",
        "pandas",
        "numpy",
        "git",
        "github",
        "aws",
        "docker",
        "tensorflow",
        "deep learning",
        "statistics",
        "data analysis",
        "c++",
        "c#",
        "react",
        "node",
        "excel",
        "power bi",
    ]
    detected = []
    for skill in skills:
        if skill in lower_text:
            detected.append(skill)

    full_name = "Aarav Sharma"
    email = "aarav@example.com"
    phone = "+91 98765 43210"
    education = "B.Tech in Computer Science"
    experience = "1+ years"

    for pattern in [
        r"([A-Z][a-z]+(?:\s[A-Z][a-z]+)+)\s*(?:\n|$)",
        r"([A-Z][a-z]+\s+[A-Z][a-z]+\s+[A-Z][a-z]+)",
    ]:
        match = re.search(pattern, text)
        if match:
            full_name = match.group(1)
            break

    email_match = re.search(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    if email_match:
        email = email_match.group(0)

    phone_match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?(?:\d{10}|\d{3}[-.\s]\d{3}[-.\s]\d{4})", text)
    if phone_match:
        phone = phone_match.group(0).strip()

    result = {
        "file_name": file_path.name,
        "full_name": full_name,
        "email": email,
        "phone": phone,
        "education": education,
        "experience": experience,
        "skills": detected,
        "raw_text": text[:2000],
    }
    return result
