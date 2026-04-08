#!/bin/bash

# Stop SHIELD Questionnaire Gunicorn Server

PID_FILE="gunicorn.pid"

if [ ! -f $PID_FILE ]; then
    echo "PID file not found. Server may not be running."
    exit 1
fi

PID=$(cat $PID_FILE)

if ps -p $PID > /dev/null 2>&1; then
    echo "Stopping SHIELD Questionnaire (PID: $PID)..."
    kill -TERM $PID
    
    # Wait for graceful shutdown
    sleep 2
    
    if ps -p $PID > /dev/null 2>&1; then
        echo "Forcing shutdown..."
        kill -9 $PID
    fi
    
    rm $PID_FILE
    echo "Server stopped successfully"
else
    echo "Process $PID not found. Removing stale PID file."
    rm $PID_FILE
fi
