# Quiz Platform Test Suite

Comprehensive test suite for the quiz platform application covering backend, frontend, and integration tests.

## Test Structure

### Backend Tests (37 tests)
- `conftest.py` - Test fixtures and setup
- `test_quiz_start.py` - Tests for quiz start endpoint
- `test_quiz_session.py` - Tests for session management
- `test_quiz_submit.py` - Tests for quiz submission
- `test_edge_cases.py` - Edge cases and additional validations

### Frontend Tests
- `frontend/__tests__/api.test.js` - API service tests
- `frontend/__tests__/QuizList.test.js` - QuizList component tests
- `frontend/__tests__/Quiz.test.js` - Quiz component tests

### Integration Tests
- `integration/test_full_flow.py` - Full stack end-to-end tests

## Installation

**Option 1: Use existing backend venv (Recommended)**

```bash
cd /home/brook/quiz-platform/repository_after/backend
source venv/bin/activate
pip install -r ../../../tests/requirements.txt
cd ../../..
pytest tests/ -v
```

**Option 2: Create new test venv**

```bash
cd /home/brook/quiz-platform/tests
python3 -m venv test_venv
source test_venv/bin/activate
pip install -r ../repository_after/backend/requirements.txt
pip install -r requirements.txt
cd ..
pytest tests/ -v
```

## Running Tests

From the quiz-platform root directory (with venv activated):

```bash
pytest tests/ -v
```

Or run specific test files:

```bash
pytest tests/test_quiz_start.py -v
pytest tests/test_quiz_submit.py -v
```

Or run with coverage:

```bash
pytest tests/ --cov=repository_after/backend --cov-report=html
```

## Test Coverage

### Quiz Start Tests
- ✅ Successful quiz start
- ✅ Email validation
- ✅ Missing fields validation
- ✅ Quiz not found
- ✅ Active session conflict
- ✅ 24-hour cooldown
- ✅ Insufficient questions
- ✅ Email case insensitivity
- ✅ Multiple users can start same quiz

### Session Tests
- ✅ Session retrieval
- ✅ Question order preservation
- ✅ Session not found
- ✅ Expired session handling
- ✅ Time remaining calculation
- ✅ No answer exposure

### Submit Tests
- ✅ Successful submission
- ✅ Duplicate answer detection
- ✅ Missing answers validation
- ✅ Invalid answer options
- ✅ Invalid answer format
- ✅ Invalid session ID
- ✅ Expired session submission
- ✅ Double submit prevention
- ✅ Stats updates
- ✅ Multiple submissions stats
- ✅ Global rank calculation
- ✅ Pass/fail threshold (70%)

### Edge Cases
- ✅ CASCADE delete on quiz deletion
- ✅ CHECK constraint validation
- ✅ Race condition handling
- ✅ Empty email string
- ✅ Email whitespace trimming
- ✅ Question ID mismatch
- ✅ Session expiration timing
- ✅ Stats preservation
- ✅ Index existence

### Frontend Tests
- ✅ API service error handling
- ✅ QuizList: Quiz display, email validation, start flow
- ✅ Quiz: Question rendering, answer selection, navigation, submission
- ✅ Error display and user feedback

### Integration Tests
- ✅ Complete quiz flow (start → answer → submit → results)
- ✅ 24-hour cooldown enforcement
- ✅ Session expiration handling
- ✅ Duplicate answer rejection
- ✅ Error propagation to frontend

## Running All Tests

**Quick run (backend + integration):**
```bash
./tests/run_all_tests.sh
```

**Backend tests only:**
```bash
pytest tests/test_*.py -v
```

**Integration tests only:**
```bash
pytest tests/integration/ -v
```

**Frontend tests:**
```bash
cd tests/frontend
npm install
npm test
```

## All Tests Should Pass

When run against `repository_after/`, all tests should pass, confirming:
- All 8 checklist fixes are working
- Frontend components work correctly
- Full stack integration works end-to-end
- Edge cases are handled
- No regressions exist
- Application is production-ready

