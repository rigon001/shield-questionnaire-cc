#!/bin/bash

# Run SHIELD Questionnaire with Gunicorn

# Configuration
HOST="0.0.0.0"
PORT=8006
WORKERS=4
TIMEOUT=120
APP_MODULE="app:app"
PID_FILE="gunicorn.pid"
LOG_DIR="logs"

# Create logs directory if not exists
mkdir -p $LOG_DIR

# Check if already running
if [ -f $PID_FILE ]; then
    PID=$(cat $PID_FILE)
    if ps -p $PID > /dev/null 2>&1; then
        echo "Gunicorn is already running with PID $PID"
        exit 1
    else
        echo "Removing stale PID file"
        rm $PID_FILE
    fi
fi

# Start Gunicorn
echo "Starting SHIELD Questionnaire on port $PORT..."

gunicorn $APP_MODULE \
    --bind $HOST:$PORT \
    --workers $WORKERS \
    --worker-class uvicorn.workers.UvicornWorker \
    --timeout $TIMEOUT \
    --pid $PID_FILE \
    --access-logfile $LOG_DIR/access.log \
    --error-logfile $LOG_DIR/error.log \
    --log-level info \
    --daemon

if [ $? -eq 0 ]; then
    echo "SHIELD Questionnaire started successfully!"
    echo "Access at: http://localhost:$PORT (port $PORT)"
    echo "PID: $(cat $PID_FILE)"
else
    echo "Failed to start application"
    exit 1
fi
