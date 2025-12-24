# Integration Tests

Critical integration tests that verify the full stack works together (Frontend API → Backend → Database).

## Test Coverage

### Full Flow Tests
- ✅ Complete quiz flow: Start → Answer → Submit → Results
- ✅ 24-hour cooldown enforcement
- ✅ Session expiration handling
- ✅ Duplicate answer rejection
- ✅ Error handling and propagation

## Running Integration Tests

From the quiz-platform root directory:

```bash
# Activate test environment
cd /home/brook/quiz-platform
source ../test_venv/bin/activate  # or use backend venv

# Run integration tests
pytest tests/integration/ -v
```

## What These Tests Verify

1. **End-to-End Flow**: The complete user journey from quiz selection to results
2. **Time-Based Logic**: Cooldowns and session expiration work correctly
3. **Data Integrity**: Duplicate answers and invalid data are rejected
4. **Error Handling**: API errors are properly formatted for frontend consumption

These tests complement the backend unit tests by verifying the system works as a whole.

