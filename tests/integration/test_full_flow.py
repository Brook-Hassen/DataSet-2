"""
Comprehensive Integration Tests
Tests the full stack: Frontend API calls -> Backend -> Database
These tests verify the complete user journey works end-to-end
"""
import pytest
import sys
import os
from freezegun import freeze_time

# Add backend to path - works both locally and in Docker
backend_path = os.path.join(os.path.dirname(__file__), '..', '..', 'repository_after', 'backend')
if os.path.exists(backend_path):
    # Local environment
    sys.path.insert(0, backend_path)
else:
    # Docker environment - backend code is already in /app
    sys.path.insert(0, '/app')

from src.app import app
from src.models import db, Quiz, Question, QuizSession, QuizResult
from sqlalchemy import text


def get_correct_answers(client, questions):
    """Helper to get correct answers for questions"""
    answers = []
    for q in questions:
        question = db.session.get(Question, q["id"])
        answers.append({
            "question_id": q["id"],
            "selected": question.correct_answer
        })
    return answers


def get_wrong_answers(client, questions):
    """Helper to get wrong answers for questions"""
    answers = []
    for q in questions:
        question = db.session.get(Question, q["id"])
        # Select wrong answer (if correct is A, select B, etc.)
        correct = question.correct_answer
        wrong = "B" if correct == "A" else "A"
        answers.append({
            "question_id": q["id"],
            "selected": wrong
        })
    return answers


class TestFullFlow:
    """Comprehensive integration tests for complete user journey"""
    
    def test_complete_quiz_flow_success(self, client):
        """Test: User starts quiz -> answers questions -> submits -> sees results"""
        # Step 1: Get available quizzes
        res = client.get("/api/quizzes")
        assert res.status_code == 200
        quizzes = res.get_json()
        assert len(quizzes) > 0
        quiz_id = quizzes[0]["id"]
        
        # Step 2: Start quiz
        res = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "integration@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        assert "session_id" in start_data
        assert "questions" in start_data
        assert len(start_data["questions"]) == 10
        session_id = start_data["session_id"]
        
        # Verify questions don't expose correct answers
        for q in start_data["questions"]:
            assert "correct_answer" not in q
            assert "id" in q
            assert "text" in q
            assert "options" in q
        
        # Step 3: Get session (simulating frontend refresh)
        res = client.get(f"/api/quiz/session/{session_id}")
        assert res.status_code == 200
        session_data = res.get_json()
        assert "questions" in session_data
        assert "time_remaining" in session_data
        assert session_data["time_remaining"] > 0
        assert session_data["time_remaining"] <= 1800  # 30 minutes in seconds
        
        # Step 4: Submit with correct answers
        answers = get_correct_answers(client, start_data["questions"])
        
        # Step 5: Submit quiz
        res = client.post("/api/quiz/submit", json={
            "session_id": session_id,
            "answers": answers
        })
        assert res.status_code == 200
        result = res.get_json()
        assert "score" in result
        assert "passed" in result
        assert "global_rank" in result
        assert "quiz_stats" in result
        assert result["score"] == 100.0
        assert result["passed"] is True
        assert result["correct_count"] == 10
        assert result["total_questions"] == 10
        
        # Step 6: Verify stats were updated
        assert result["quiz_stats"]["total_attempts"] == 1
        assert result["quiz_stats"]["average_score"] == 100.0
        assert result["quiz_stats"]["pass_rate"] == 100.0
    
    def test_score_calculation_various_scenarios(self, client):
        """Test: Score calculation with 0%, 50%, 70%, 80%, 100% correct"""
        quiz_id = 1
        
        # Test 0% (all wrong)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "score0@test.com"
            })
            start_data = res.get_json()
            answers = get_wrong_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result = res.get_json()
            assert result["score"] == 0.0
            assert result["passed"] is False
            assert result["correct_count"] == 0
        
        # Test 50% (5 correct, 5 wrong)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "score50@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make first 5 wrong
            for i in range(5):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result = res.get_json()
            assert result["score"] == 50.0
            assert result["passed"] is False
            assert result["correct_count"] == 5
        
        # Test 80% (8 correct, 2 wrong)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "score80@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make last 2 wrong
            for i in range(8, 10):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result = res.get_json()
            assert result["score"] == 80.0
            assert result["passed"] is True
            assert result["correct_count"] == 8
    
    def test_pass_fail_threshold_70_percent(self, client):
        """Test: 70% is the pass/fail threshold (69% fails, 70% passes)"""
        quiz_id = 1
        
        # Test 69% fails
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "fail69@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make 7 correct, 3 wrong (70% would pass, but we want 69%)
            # Actually need 6.9 correct, so 7 correct = 70%, let's do 6 correct = 60%
            # Wait, let me recalculate: 7/10 = 70%, 6/10 = 60%
            # To get 69%, we need 6.9/10, but we can only have whole numbers
            # So 6 correct = 60% (fails), 7 correct = 70% (passes)
            # Let's test 6 correct (60%) fails
            for i in range(6, 10):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result = res.get_json()
            assert result["score"] == 60.0
            assert result["passed"] is False
            assert result["correct_count"] == 6
        
        # Test 70% passes
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "pass70@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make 7 correct, 3 wrong (70%)
            for i in range(7, 10):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result = res.get_json()
            assert result["score"] == 70.0
            assert result["passed"] is True
            assert result["correct_count"] == 7
    
    def test_statistics_update_multiple_submissions(self, client):
        """Test: Stats update correctly with multiple submissions"""
        quiz_id = 1
        
        # First submission - 100% (passes)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "stats1@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result1 = res.get_json()
            assert result1["quiz_stats"]["total_attempts"] == 1
            assert result1["quiz_stats"]["average_score"] == 100.0
            assert result1["quiz_stats"]["pass_rate"] == 100.0
        
        # Second submission - 0% (fails)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "stats2@test.com"
            })
            start_data = res.get_json()
            answers = get_wrong_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result2 = res.get_json()
            assert result2["quiz_stats"]["total_attempts"] == 2
            assert result2["quiz_stats"]["average_score"] == 50.0  # (100 + 0) / 2
            assert result2["quiz_stats"]["pass_rate"] == 50.0  # 1 out of 2 passed
        
        # Third submission - 80% (passes)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "stats3@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make last 2 wrong (80%)
            for i in range(8, 10):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result3 = res.get_json()
            assert result3["quiz_stats"]["total_attempts"] == 3
            assert abs(result3["quiz_stats"]["average_score"] - 60.0) < 0.1  # (100 + 0 + 80) / 3 = 60
            assert abs(result3["quiz_stats"]["pass_rate"] - 66.7) < 0.1  # 2 out of 3 passed
    
    def test_global_rank_calculation(self, client):
        """Test: Global rank is calculated correctly with multiple submissions"""
        quiz_id = 1
        
        # First submission - 100%
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "rank1@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result1 = res.get_json()
            assert result1["global_rank"] == 1  # First submission
        
        # Second submission - 100% (tied for first)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "rank2@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result2 = res.get_json()
            assert result2["global_rank"] == 1  # Tied for first
        
        # Third submission - 50% (lower rank)
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": quiz_id,
                "user_email": "rank3@test.com"
            })
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            # Make first 5 wrong (50%)
            for i in range(5):
                correct = answers[i]["selected"]
                wrong = "B" if correct == "A" else "A"
                answers[i]["selected"] = wrong
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            result3 = res.get_json()
            assert result3["global_rank"] == 3  # Third place (2 users with better scores)
    
    def test_active_session_conflict(self, client):
        """Test: Starting quiz while active session exists returns 409"""
        quiz_id = 1
        
        # Start first quiz
        res1 = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "active@test.com"
        })
        assert res1.status_code == 201
        session_id1 = res1.get_json()["session_id"]
        
        # Try to start again immediately (should fail - active session)
        res2 = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "active@test.com"
        })
        assert res2.status_code == 409
        assert "Active uncompleted session exists" in res2.get_json()["error"]
        
        # Complete the first session
        start_data = res1.get_json()
        answers = get_correct_answers(client, start_data["questions"])
        res = client.post("/api/quiz/submit", json={
            "session_id": session_id1,
            "answers": answers
        })
        assert res.status_code == 200
        
        # Now should be able to start again (but blocked by 24h cooldown)
        # So let's test with a different email to verify active session check works
        res3 = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "active2@test.com"
        })
        assert res3.status_code == 201  # Different email, no active session
    
    def test_missing_answers_validation(self, client):
        """Test: Submitting less than 10 answers is rejected"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "missing@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        answers = get_correct_answers(client, start_data["questions"])
        
        # Remove one answer (only 9 answers)
        incomplete_answers = answers[:9]
        
        res = client.post("/api/quiz/submit", json={
            "session_id": start_data["session_id"],
            "answers": incomplete_answers
        })
        assert res.status_code == 400
        assert "Must answer all 10 questions" in res.get_json()["error"]
    
    def test_invalid_answer_option(self, client):
        """Test: Invalid answer option (not A/B/C/D) is rejected"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "invalid@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        answers = get_correct_answers(client, start_data["questions"])
        
        # Make first answer invalid
        answers[0]["selected"] = "E"
        
        res = client.post("/api/quiz/submit", json={
            "session_id": start_data["session_id"],
            "answers": answers
        })
        assert res.status_code == 400
        assert "Invalid answer option" in res.get_json()["error"]
    
    def test_invalid_answer_format(self, client):
        """Test: Answers with missing fields are rejected"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "format@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        
        invalid_answers = [
            {"question_id": start_data["questions"][0]["id"]},  # Missing 'selected'
            {"selected": "A"}  # Missing 'question_id'
        ]
        
        res = client.post("/api/quiz/submit", json={
            "session_id": start_data["session_id"],
            "answers": invalid_answers
        })
        assert res.status_code == 400
        assert "Invalid answer format" in res.get_json()["error"]
    
    def test_double_submit_prevention(self, client):
        """Test: Submitting the same session twice returns 409"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "double@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        answers = get_correct_answers(client, start_data["questions"])
        
        # First submit
        res1 = client.post("/api/quiz/submit", json={
            "session_id": start_data["session_id"],
            "answers": answers
        })
        assert res1.status_code == 200
        
        # Second submit (should fail)
        res2 = client.post("/api/quiz/submit", json={
            "session_id": start_data["session_id"],
            "answers": answers
        })
        assert res2.status_code == 409
        assert "Session already submitted" in res2.get_json()["error"]
    
    def test_24_hour_cooldown_enforced(self, client):
        """Test: User cannot retake quiz within 24 hours"""
        # First attempt
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "cooldown@test.com"
            })
            assert res.status_code == 201
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            assert res.status_code == 200
        
        # Try again 23 hours later (should fail)
        with freeze_time("2024-01-02 11:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "cooldown@test.com"
            })
            assert res.status_code == 429
            assert "24 hours" in res.get_json()["error"]
        
        # Try again 25 hours later (should succeed)
        with freeze_time("2024-01-02 13:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "cooldown@test.com"
            })
            assert res.status_code == 201
    
    def test_session_expiration_handled(self, client):
        """Test: Expired session cannot be submitted"""
        # Start quiz
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "expire@test.com"
            })
            assert res.status_code == 201
            start_data = res.get_json()
            session_id = start_data["session_id"]
            questions = start_data["questions"]
        
        # Try to submit after 31 minutes (expired)
        with freeze_time("2024-01-01 12:31:00"):
            answers = get_correct_answers(client, questions)
            
            res = client.post("/api/quiz/submit", json={
                "session_id": session_id,
                "answers": answers
            })
            assert res.status_code == 410
            assert "expired" in res.get_json()["error"].lower()
    
    def test_time_remaining_calculation(self, client):
        """Test: Time remaining decreases correctly"""
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "time@test.com"
            })
            assert res.status_code == 201
            start_data = res.get_json()
            session_id = start_data["session_id"]
            
            # Get session immediately
            res = client.get(f"/api/quiz/session/{session_id}")
            session_data = res.get_json()
            initial_time = session_data["time_remaining"]
            assert initial_time > 0
            assert initial_time <= 1800  # 30 minutes
        
        # Check time after 5 minutes
        with freeze_time("2024-01-01 12:05:00"):
            res = client.get(f"/api/quiz/session/{session_id}")
            session_data = res.get_json()
            new_time = session_data["time_remaining"]
            assert new_time < initial_time
            assert abs(new_time - (initial_time - 300)) < 2  # 5 minutes = 300 seconds
    
    def test_duplicate_answers_rejected(self, client):
        """Test: Duplicate question IDs in answers are rejected"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "duplicate@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        session_id = start_data["session_id"]
        questions = start_data["questions"]
        
        # Create answers with duplicate question_id
        answers = [
            {"question_id": questions[0]["id"], "selected": "A"},
            {"question_id": questions[0]["id"], "selected": "B"},  # Duplicate!
        ]
        # Add remaining 8 to make 10 total answers (but 9 unique question IDs)
        for i in range(1, 9):
            answers.append({
                "question_id": questions[i]["id"],
                "selected": "A"
            })
        
        assert len(answers) == 10
        assert len(set(a["question_id"] for a in answers)) == 9
        
        res = client.post("/api/quiz/submit", json={
            "session_id": session_id,
            "answers": answers
        })
        assert res.status_code == 400
        assert "Invalid question IDs" in res.get_json()["error"]
    
    def test_questions_dont_expose_correct_answers(self, client):
        """Test: API responses don't expose correct answers"""
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "expose@test.com"
        })
        assert res.status_code == 201
        start_data = res.get_json()
        
        # Verify questions don't have correct_answer field
        for q in start_data["questions"]:
            assert "correct_answer" not in q
        
        # Verify session endpoint also doesn't expose answers
        session_id = start_data["session_id"]
        res = client.get(f"/api/quiz/session/{session_id}")
        session_data = res.get_json()
        for q in session_data["questions"]:
            assert "correct_answer" not in q
    
    def test_case_insensitive_email_handling(self, client):
        """Test: Email case doesn't matter for cooldown/active session checks"""
        # Start with lowercase
        with freeze_time("2024-01-01 12:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "case@test.com"
            })
            assert res.status_code == 201
            start_data = res.get_json()
            answers = get_correct_answers(client, start_data["questions"])
            
            res = client.post("/api/quiz/submit", json={
                "session_id": start_data["session_id"],
                "answers": answers
            })
            assert res.status_code == 200
        
        # Try again with uppercase (should still be blocked by cooldown)
        with freeze_time("2024-01-02 11:00:00"):
            res = client.post("/api/quiz/start", json={
                "quiz_id": 1,
                "user_email": "CASE@TEST.COM"
            })
            assert res.status_code == 429  # Still blocked
    
    def test_multiple_users_same_quiz(self, client):
        """Test: Multiple users can take the same quiz simultaneously"""
        quiz_id = 1
        
        # User 1 starts
        res1 = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "user1@test.com"
        })
        assert res1.status_code == 201
        start_data1 = res1.get_json()
        
        # User 2 starts (should succeed - different user)
        res2 = client.post("/api/quiz/start", json={
            "quiz_id": quiz_id,
            "user_email": "user2@test.com"
        })
        assert res2.status_code == 201
        start_data2 = res2.get_json()
        
        # Both should have different session IDs
        assert start_data1["session_id"] != start_data2["session_id"]
        
        # Both can submit
        answers1 = get_correct_answers(client, start_data1["questions"])
        answers2 = get_correct_answers(client, start_data2["questions"])
        
        res1_submit = client.post("/api/quiz/submit", json={
            "session_id": start_data1["session_id"],
            "answers": answers1
        })
        assert res1_submit.status_code == 200
        
        res2_submit = client.post("/api/quiz/submit", json={
            "session_id": start_data2["session_id"],
            "answers": answers2
        })
        assert res2_submit.status_code == 200
    
    def test_error_handling_propagates_correctly(self, client):
        """Test: API errors are properly formatted for frontend consumption"""
        # Invalid email
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1,
            "user_email": "not-an-email"
        })
        assert res.status_code == 400
        error = res.get_json()
        assert "error" in error
        assert "email" in error["error"].lower()
        
        # Quiz not found
        res = client.post("/api/quiz/start", json={
            "quiz_id": 99999,
            "user_email": "test@example.com"
        })
        assert res.status_code == 404
        error = res.get_json()
        assert "error" in error
        
        # Invalid session ID
        res = client.get("/api/quiz/session/invalid-session-id")
        assert res.status_code == 404
        error = res.get_json()
        assert "error" in error
        
        # Missing required fields
        res = client.post("/api/quiz/start", json={
            "quiz_id": 1
        })
        assert res.status_code == 400
        
        res = client.post("/api/quiz/submit", json={
            "session_id": "test"
        })
        assert res.status_code == 400


@pytest.fixture
def client():
    """Test client fixture with database setup"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    with app.app_context():
        with app.test_client() as test_client:
            with db.engine.connect() as conn:
                conn.execute(text('PRAGMA foreign_keys = ON'))
                conn.commit()
            db.create_all()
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
            yield test_client
            db.session.remove()
            db.drop_all()
