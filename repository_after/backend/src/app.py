import json
import uuid
import re
from datetime import datetime, timedelta, timezone
from flask import Flask, request, jsonify
from flask_cors import CORS
from sqlalchemy import text, func
from .models import db, Quiz, Question, QuizSession, QuizResult

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configuration
import os
import sys
# Check if we're being imported by pytest (tests)
is_testing = 'pytest' in sys.modules or 'PYTEST_CURRENT_TEST' in os.environ

if is_testing:
    # Use in-memory database for tests
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
else:
    # Use instance directory for local development, /app/data for Docker
    # Check for instance relative to backend directory (parent of src/)
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    instance_path = os.path.join(backend_dir, 'instance', 'quiz_platform.db')
    default_path = instance_path if os.path.exists(os.path.dirname(instance_path)) else '/app/data/quiz_platform.db'
    db_path = os.environ.get('DATABASE_PATH', default_path)
    # Handle both file paths and full SQLite URIs
    if db_path.startswith('sqlite:///'):
        app.config['SQLALCHEMY_DATABASE_URI'] = db_path
    else:
        # Ensure directory exists
        db_dir = os.path.dirname(db_path)
        if db_dir and not os.path.exists(db_dir):
            os.makedirs(db_dir, exist_ok=True)
        app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{os.path.abspath(db_path)}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {'check_same_thread': False}
}

# Initialize database
db.init_app(app)

# Helper functions
def get_utc_now():
    """Return current UTC time as ISO 8601 string"""
    return datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z')

def parse_utc_timestamp(timestamp_str):
    """Parse ISO 8601 timestamp string to datetime object (timezone-aware)"""
    if timestamp_str.endswith('Z'):
        timestamp_str = timestamp_str[:-1] + '+00:00'
    dt = datetime.fromisoformat(timestamp_str)
    # Ensure timezone-aware
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt

def calculate_time_remaining(expires_at_str):
    """Calculate remaining time in seconds"""
    expires_at = parse_utc_timestamp(expires_at_str)
    now = datetime.now(timezone.utc)
    if expires_at <= now:
        return 0
    return int((expires_at - now).total_seconds())

def is_valid_email(email):
    """Basic email validation"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

# Routes
@app.route('/api/quizzes', methods=['GET'])
def get_quizzes():
    """Get all available quizzes"""
    try:
        quizzes = Quiz.query.all()
        return jsonify([{
            'id': q.id,
            'title': q.title,
            'difficulty': q.difficulty,
            'total_attempts': q.total_attempts,
            'average_score': round(q.average_score, 1),
            'pass_rate': round(q.pass_rate, 1)
        } for q in quizzes]), 200
    except Exception as e:
        return jsonify({'error': 'Failed to fetch quizzes'}), 500

@app.route('/api/quiz/start', methods=['POST'])
def start_quiz():
    """Start a new quiz session"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data or 'quiz_id' not in data or 'user_email' not in data:
            return jsonify({'error': 'Missing required fields: quiz_id and user_email'}), 400
        
        quiz_id = data['quiz_id']
        user_email = data['user_email'].strip().lower()
        
        # Validate email format
        if not is_valid_email(user_email):
            return jsonify({'error': 'Invalid email format'}), 400
        
        # Check if quiz exists
        quiz = db.session.get(Quiz, quiz_id)
        if not quiz:
            return jsonify({'error': 'Quiz not found'}), 404
        
        # Check 1: User completed this quiz in last 24 hours
        twenty_four_hours_ago = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat().replace('+00:00', 'Z')
        recent_completion = QuizResult.query.filter(
            QuizResult.user_email == user_email,
            QuizResult.quiz_id == quiz_id,
            QuizResult.submitted_at >= twenty_four_hours_ago
        ).first()
        
        if recent_completion:
            return jsonify({'error': 'Cannot retake quiz within 24 hours'}), 429
        
        # Check 2: Active uncompleted session exists
        active_session = QuizSession.query.filter(
            QuizSession.user_email == user_email,
            QuizSession.quiz_id == quiz_id,
            QuizSession.completed == 0
        ).first()
        
        if active_session:
            # Check if the active session has expired
            if calculate_time_remaining(active_session.expires_at) > 0:
                return jsonify({'error': 'Active uncompleted session exists'}), 409
        
        # Get all questions for this quiz
        all_questions = Question.query.filter_by(quiz_id=quiz_id).all()
        if len(all_questions) < 10:
            return jsonify({'error': 'Insufficient questions for quiz'}), 500
        
        # Randomly select 10 questions
        import random
        selected_questions = random.sample(all_questions, 10)
        question_ids = [q.id for q in selected_questions]
        
        # Generate unique session ID
        session_id = str(uuid.uuid4())
        created_at = get_utc_now()
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat().replace('+00:00', 'Z')
        
        # Create new session
        new_session = QuizSession(
            session_id=session_id,
            quiz_id=quiz_id,
            user_email=user_email,
            question_ids=json.dumps(question_ids),  # Store as JSON string
            created_at=created_at,
            expires_at=expires_at,
            completed=0
        )
        
        db.session.add(new_session)
        db.session.commit()
        
        # Prepare response (exclude correct answers)
        response_questions = [{
            'id': q.id,
            'text': q.question_text,
            'options': {
                'A': q.option_a,
                'B': q.option_b,
                'C': q.option_c,
                'D': q.option_d
            }
        } for q in selected_questions]
        
        return jsonify({
            'session_id': session_id,
            'questions': response_questions,
            'expires_at': expires_at
        }), 201
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to start quiz: {str(e)}'}), 500

@app.route('/api/quiz/session/<session_id>', methods=['GET'])
def get_session(session_id):
    """Get session details and questions"""
    try:
        session = db.session.get(QuizSession, session_id)
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Check if session has expired
        time_remaining = calculate_time_remaining(session.expires_at)
        if time_remaining <= 0:
            return jsonify({'error': 'Session expired'}), 410
        
        # Parse question IDs from JSON string
        question_ids = json.loads(session.question_ids)
        
        # Get questions in the same order as stored
        questions = Question.query.filter(Question.id.in_(question_ids)).all()
        question_map = {q.id: q for q in questions}
        ordered_questions = [question_map[qid] for qid in question_ids if qid in question_map]
        
        # Prepare response (exclude correct answers)
        response_questions = [{
            'id': q.id,
            'text': q.question_text,
            'options': {
                'A': q.option_a,
                'B': q.option_b,
                'C': q.option_c,
                'D': q.option_d
            }
        } for q in ordered_questions]
        
        return jsonify({
            'questions': response_questions,
            'time_remaining': time_remaining
        }), 200
        
    except Exception as e:
        return jsonify({'error': f'Failed to get session: {str(e)}'}), 500

@app.route('/api/quiz/submit', methods=['POST'])
def submit_quiz():
    """Submit quiz answers and calculate results"""
    try:
        data = request.get_json()
        
        # Validate required fields
        if not data or 'session_id' not in data or 'answers' not in data:
            return jsonify({'error': 'Missing required fields: session_id and answers'}), 400
        
        session_id = data['session_id']
        answers = data['answers']
        
        # Start a transaction with row-level locking
        session = db.session.query(QuizSession).with_for_update().filter_by(
            session_id=session_id
        ).first()
        
        if not session:
            return jsonify({'error': 'Session not found'}), 404
        
        # Check if session has expired
        if calculate_time_remaining(session.expires_at) <= 0:
            return jsonify({'error': 'Session expired'}), 410
        
        # Check if session was already submitted
        if session.completed == 1:
            return jsonify({'error': 'Session already submitted'}), 409
        
        # Parse question IDs
        question_ids = json.loads(session.question_ids)
        
        # Validate answer format first (before count check)
        for answer in answers:
            if 'question_id' not in answer or 'selected' not in answer:
                return jsonify({'error': 'Invalid answer format'}), 400
            if answer['selected'] not in ['A', 'B', 'C', 'D']:
                return jsonify({'error': 'Invalid answer option'}), 400
        
        # Validate answer count
        if len(answers) != 10:
            return jsonify({'error': 'Must answer all 10 questions'}), 400
        
        # Validate all question IDs are present and no duplicates
        answer_question_ids = [a['question_id'] for a in answers]
        if len(set(answer_question_ids)) != 10 or sorted(answer_question_ids) != sorted(question_ids):
            return jsonify({'error': 'Invalid question IDs in answers'}), 400
        
        # Get questions and calculate score
        questions = Question.query.filter(Question.id.in_(question_ids)).all()
        question_map = {q.id: q for q in questions}
        answer_map = {a['question_id']: a['selected'] for a in answers}
        
        correct_count = 0
        for q_id in question_ids:
            if q_id in question_map and q_id in answer_map:
                if answer_map[q_id] == question_map[q_id].correct_answer:
                    correct_count += 1
        
        score = (correct_count / 10) * 100
        passed = score >= 70
        
        # Lock the quiz row for statistics update
        quiz = db.session.query(Quiz).with_for_update().filter_by(id=session.quiz_id).first()
        
        # Update quiz statistics
        old_attempts = quiz.total_attempts or 0
        new_attempts = old_attempts + 1
        
        # Update average score
        if old_attempts == 0:
            quiz.average_score = score
        else:
            quiz.average_score = ((quiz.average_score * old_attempts) + score) / new_attempts
        
        quiz.total_attempts = new_attempts
        
        # Track passes directly to avoid race on aggregate count
        quiz.total_passes = (quiz.total_passes or 0) + (1 if passed else 0)
        quiz.pass_rate = (quiz.total_passes / new_attempts) * 100
        
        # Calculate global rank (number of users with better score + 1)
        better_scores = db.session.query(func.count(QuizResult.id)).filter(
            QuizResult.quiz_id == session.quiz_id,
            QuizResult.score > score
        ).scalar() or 0
        
        global_rank = better_scores + 1
        
        # Save quiz result
        new_result = QuizResult(
            session_id=session_id,
            quiz_id=session.quiz_id,
            user_email=session.user_email,
            score=score,
            passed=1 if passed else 0,
            submitted_at=get_utc_now()
        )
        
        # Mark session as completed
        session.completed = 1
        
        db.session.add(new_result)
        db.session.commit()
        
        # Return response
        return jsonify({
            'score': round(score, 1),
            'passed': passed,
            'correct_count': correct_count,
            'total_questions': 10,
            'global_rank': global_rank,
            'quiz_stats': {
                'total_attempts': quiz.total_attempts,
                'average_score': round(quiz.average_score, 1),
                'pass_rate': round(quiz.pass_rate, 1)
            }
        }), 200
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'error': f'Failed to submit quiz: {str(e)}'}), 500

# Initialize database (skip during testing or if database file doesn't exist)
# This allows tests to import app without requiring the database file to exist
# Check if we're being imported by pytest (tests)
import sys
is_testing = 'pytest' in sys.modules or 'PYTEST_CURRENT_TEST' in os.environ or app.config.get('TESTING', False)

if not is_testing:
    try:
        db_uri = app.config.get('SQLALCHEMY_DATABASE_URI', '')
        # Skip if in-memory database
        if ':memory:' not in db_uri:
            # Check if database path exists and is accessible
            if db_uri.startswith('sqlite:///'):
                db_path = db_uri.replace('sqlite:///', '')
                # If path doesn't exist, create directory if needed
                if db_path and db_path != ':memory:':
                    db_dir = os.path.dirname(db_path)
                    if db_dir and not os.path.exists(db_dir):
                        try:
                            os.makedirs(db_dir, exist_ok=True)
                        except Exception:
                            pass  # Skip if can't create directory
            
            with app.app_context():
                # Enable foreign keys in SQLite
                with db.engine.connect() as conn:
                    conn.execute(text('PRAGMA foreign_keys = ON'))
                    conn.commit()
                
                # Create all tables (only if they don't exist)
                db.create_all()
                print("Database initialized successfully!")
    except (Exception, OSError):
        # If database file doesn't exist or can't be created, skip silently
        # Tests will set up their own database, and the app will create it on first run
        pass

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=5000)