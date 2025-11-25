#!/bin/sh
mkdir -p /logs
touch /logs/server.log
touch /tmp/healthy
python /app/server.py
