#!/bin/bash
# Script to run tests with proper virtual environment setup

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
BACKEND_DIR="$PROJECT_ROOT/repository_after/backend"

echo "=== Quiz Platform Test Runner ==="
echo ""

# Check if backend venv exists
if [ -d "$BACKEND_DIR/venv" ]; then
    echo "✓ Found backend virtual environment"
    echo "Activating venv and installing test dependencies..."
    source "$BACKEND_DIR/venv/bin/activate"
    pip install -q -r "$SCRIPT_DIR/requirements.txt"
    echo "✓ Dependencies installed"
else
    echo "✗ Backend venv not found. Creating test venv..."
    if [ ! -d "$SCRIPT_DIR/test_venv" ]; then
        cd "$SCRIPT_DIR"
        python3 -m venv test_venv
        source test_venv/bin/activate
        pip install -q -r "$BACKEND_DIR/requirements.txt"
        pip install -q -r "$SCRIPT_DIR/requirements.txt"
        echo "✓ Test venv created and dependencies installed"
    else
        source "$SCRIPT_DIR/test_venv/bin/activate"
        echo "✓ Using existing test venv"
    fi
fi

echo ""
echo "Running tests..."
echo ""

cd "$PROJECT_ROOT"
pytest tests/ -v "$@"

