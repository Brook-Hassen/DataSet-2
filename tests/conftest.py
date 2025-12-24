import pytest
import sys
import os

# Add backend to path - works both locally and in Docker
# In Docker: backend code is at /app, tests are at /app/tests
# Locally: backend code is at repository_after/backend, tests are at tests
backend_path = os.path.join(os.path.dirname(__file__), '..', 'repository_after', 'backend')
if os.path.exists(backend_path):
    # Local environment
    sys.path.insert(0, backend_path)
else:
    # Docker environment - backend code is already in /app
    sys.path.insert(0, '/app')

# Set TESTING mode BEFORE importing app to prevent database connection at import time
os.environ['FLASK_ENV'] = 'testing'

# Import app after setting environment
from src.app import app
from src.models import db, Quiz, Question
from sqlalchemy import text
import json


@pytest.fixture
def client():
    """Create a test client with in-memory database"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    with app.app_context():
        # Enable foreign keys
        with db.engine.connect() as conn:
            conn.execute(text('PRAGMA foreign_keys = ON'))
            conn.commit()
        
        # Create all tables
        db.create_all()

        # Create a test quiz
        quiz = Quiz(
            title="Test Quiz",
            difficulty="Easy",
            total_attempts=0,
            total_passes=0,
            average_score=0.0,
            pass_rate=0.0
        )
        db.session.add(quiz)
        db.session.commit()

        # Create 20 questions for the quiz
        for i in range(20):
            q = Question(
                quiz_id=quiz.id,
                question_text=f"Question {i+1}: What is the answer?",
                option_a="Option A",
                option_b="Option B",
                option_c="Option C",
                option_d="Option D",
                correct_answer="A" if i % 2 == 0 else "B"
            )
            db.session.add(q)

        db.session.commit()

        yield app.test_client()

        db.session.remove()
        db.drop_all()

