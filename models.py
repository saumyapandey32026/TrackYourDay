from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

# 1. User Table (Har user ka alag account)
class User(db.Model, UserMixin):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False) # Isme encrypted password save hoga
    
    # Relationship: Ek user ke multiple study logs ho sakte hain
    logs = db.relationship('StudyLog', backref='student', lazy=True)

# 2. StudyLog Table (Har din ka study record)
class StudyLog(db.Model):
    __tablename__ = 'study_logs'
    
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False, default=datetime.utcnow)
    
    # Automatic filter aur graphs ke liye Year, Month, aur Week alag save karenge
    year = db.Column(db.Integer, nullable=False)
    month = db.Column(db.Integer, nullable=False)
    week_number = db.Column(db.Integer, nullable=False)
    
    hours = db.Column(db.Float, nullable=False) # e.g., 4.5 hours
    what_i_learned = db.Column(db.Text, nullable=False) # Topic / Notes
    
    # Foreign Key: Yeh ensure karega ki data sirf usi user ka rahe
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
