#!/bin/bash
cd /Volumes/software/new-code/autograph.ai/backend || exit 1
source venv/bin/activate
exec python -m uvicorn main:app --host 0.0.0.0 --port 8488
