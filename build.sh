#!/usr/bin/env bash
# Build script for Render / similar hosts
set -o errexit
pip install -r requirements.txt
cd backend
python manage.py collectstatic --no-input
python manage.py migrate --no-input
