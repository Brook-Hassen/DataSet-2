from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Quiz(db.Model):
    __tablename__ = 'quizzes'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.Text, nullable=False)
    difficulty = db.Column(db.Text)
    total_attempts = db.Column(db.Integer, default=0)
    total_passes = db.Column(db.Integer, default=0)
    average_score = db.Column(db.Float, default=0.0)
    pass_rate = db.Column(db.Float, default=0.0)


class Question(db.Model):
    __tablename__ = 'questions'
    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id', ondelete='CASCADE'), nullable=False)
    question_text = db.Column(db.Text, nullable=False)
    option_a = db.Column(db.Text, nullable=False)
    option_b = db.Column(db.Text, nullable=False)
    option_c = db.Column(db.Text, nullable=False)
    option_d = db.Column(db.Text, nullable=False)
    correct_answer = db.Column(db.Text, nullable=False)

    __table_args__ = (
        db.CheckConstraint("correct_answer IN ('A', 'B', 'C', 'D')", name='check_correct_answer'),
    )


class QuizSession(db.Model):
    __tablename__ = 'quiz_sessions'
    session_id = db.Column(db.Text, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id', ondelete='CASCADE'), nullable=False)
    user_email = db.Column(db.Text, nullable=False)
    question_ids = db.Column(db.Text, nullable=False)  # JSON string
    created_at = db.Column(db.Text, nullable=False)
    expires_at = db.Column(db.Text, nullable=False)
    completed = db.Column(db.Integer, default=0)

    __table_args__ = (
        db.Index('idx_sessions_user_quiz', 'user_email', 'quiz_id', 'completed'),
    )


class QuizResult(db.Model):
    __tablename__ = 'quiz_results'
    id = db.Column(db.Integer, primary_key=True)
    session_id = db.Column(db.Text, db.ForeignKey('quiz_sessions.session_id', ondelete='CASCADE'), unique=True, nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey('quizzes.id', ondelete='CASCADE'), nullable=False)
    user_email = db.Column(db.Text, nullable=False)
    score = db.Column(db.Float, nullable=False)
    passed = db.Column(db.Integer, nullable=False)
    submitted_at = db.Column(db.Text, nullable=False)

    __table_args__ = (
        db.Index('idx_results_quiz_score', 'quiz_id', 'score'),
    )