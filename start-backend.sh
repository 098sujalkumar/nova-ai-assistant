#!/bin/zsh
set -e
cd "$(dirname "$0")/backend"
source venv/bin/activate
pip install -r requirements.txt -q
echo "Starting backend at http://localhost:8000"
uvicorn app.main:app --reload --port 8000
