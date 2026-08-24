from datetime import datetime

from .database import db


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=True)
    google_id = db.Column(db.String(255), unique=True, nullable=True)
    profile_pic = db.Column(db.String(500), nullable=True)
    education = db.Column(db.String(120), default="Bachelor's Degree")
    experience_level = db.Column(db.String(50), default="Student")
    career_interest = db.Column(db.String(120), default="Data Scientist")
    role = db.Column(db.String(50), default="Student")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def __repr__(self) -> str:
        return f"<User {self.email}>"

