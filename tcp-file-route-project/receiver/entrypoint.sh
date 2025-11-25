#!/bin/sh
mkdir -p /logs /data
touch /logs/receiver.log
touch /tmp/healthy
python /app/receiver.py
