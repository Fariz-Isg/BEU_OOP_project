#!/bin/sh
# create logs dir if needed
mkdir -p /logs
touch /logs/sender.log
# touch healthy for docker-compose healthcheck
touch /tmp/healthy
python /app/sender.py
