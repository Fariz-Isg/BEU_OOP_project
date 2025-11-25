#!/bin/bash
set -e

# create data and logs dirs on host
mkdir -p data/sender data/receiver logs

# put a sample test file if not exists
if [ ! -f data/sender/testfile.bin ]; then
  echo "Creating sample testfile..."
  head -c 2MB </dev/urandom > data/sender/testfile.bin
fi

# build and run
docker-compose build
docker-compose up -d

echo "Waiting 3s for containers..."
sleep 3

# run sender container (it will pick first file in /data and send automatically)
# In our Dockerfile sender's entrypoint runs sender.py (auto-sends)
echo "Sender started inside container; wait for transfer to complete..."
sleep 8

# show sha256 comparison
echo "Original file sha256:"
sha256sum data/sender/testfile.bin

echo "Received file sha256 (on host):"
# The receiver writes to ./data/receiver/testfile.bin due to volume mount
sleep 1
if [ -f data/receiver/testfile.bin ]; then
  sha256sum data/receiver/testfile.bin
else
  echo "Received file not yet present in data/receiver/"
fi

echo "Tail logs:"
echo "----- sender.log -----"
tail -n 50 logs/sender.log || true
echo "----- server.log -----"
tail -n 50 logs/server.log || true
echo "----- receiver.log -----"
tail -n 50 logs/receiver.log || true

echo "Demo finished. To stop: docker-compose down"
