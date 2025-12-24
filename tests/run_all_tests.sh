#!/bin/bash
# Run all tests: Backend, Frontend, and Integration

set -e

echo "=== Running All Tests ==="
echo ""

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Check if test venv exists, create if not
if [ ! -d "tests/test_venv" ]; then
    echo "Creating test virtual environment..."
    cd tests
    python3 -m venv test_venv
    source test_venv/bin/activate
    pip install -q -r ../repository_after/backend/requirements.txt
    pip install -q -r requirements.txt
    cd ..
    echo -e "${GREEN}✓ Test venv created${NC}"
else
    source tests/test_venv/bin/activate
fi

echo ""
echo -e "${BLUE}=== Backend Tests ===${NC}"
pytest tests/test_*.py -v --tb=short
BACKEND_EXIT=$?

echo ""
echo -e "${BLUE}=== Integration Tests ===${NC}"
pytest tests/integration/ -v --tb=short
INTEGRATION_EXIT=$?

echo ""
echo -e "${BLUE}=== Frontend Tests ===${NC}"
echo "Note: Frontend tests require Node.js and npm"
echo "To run frontend tests:"
echo "  cd tests/frontend"
echo "  npm install"
echo "  npm test"

echo ""
if [ $BACKEND_EXIT -eq 0 ] && [ $INTEGRATION_EXIT -eq 0 ]; then
    echo -e "${GREEN}✓ All backend and integration tests passed!${NC}"
    exit 0
else
    echo "✗ Some tests failed"
    exit 1
fi

