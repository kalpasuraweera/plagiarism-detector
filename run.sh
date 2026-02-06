#!/bin/bash

# Plagiarism Detector - Unix/Linux/macOS Shell Script
# This script sets up and runs the plagiarism detection API server

echo ""
echo "========================================"
echo "  Plagiarism Detector - Unix Launcher"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python 3 is not installed or not in PATH"
    echo "Please install Python 3.11+ using:"
    echo "  macOS: brew install python@3.11"
    echo "  Ubuntu: sudo apt-get install python3.11 python3.11-venv"
    echo "  Fedora: sudo dnf install python3.11"
    exit 1
fi

echo "[1/4] Checking Python version..."
python3 --version

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "[2/4] Creating virtual environment..."
    python3 -m venv venv
    if [ $? -ne 0 ]; then
        echo "[ERROR] Failed to create virtual environment"
        exit 1
    fi
    echo "[OK] Virtual environment created"
else
    echo ""
    echo "[2/4] Virtual environment already exists"
fi

# Activate virtual environment
echo ""
echo "[3/4] Activating virtual environment..."
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to activate virtual environment"
    exit 1
fi
echo "[OK] Virtual environment activated"

# Install dependencies
echo ""
echo "[4/4] Installing dependencies (this may take a few minutes)..."
pip install -q -r requirements.txt
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to install dependencies"
    echo "Try running: pip install -r requirements.txt"
    exit 1
fi
echo "[OK] Dependencies installed"

# Start the API server
echo ""
echo "========================================"
echo "  Starting Plagiarism Detector API..."
echo "========================================"
echo ""
echo "API Server: http://localhost:8000"
echo "Interactive Docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python app/main.py
