#!/usr/bin/env python3
import os
import socket
import struct
import sys
import time
import hashlib
import logging
from logging.handlers import RotatingFileHandler

CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "4096"))
SERVER_HOST = os.environ.get("SERVER_HOST", "server")
SERVER_PORT = int(os.environ.get("SERVER_PORT", "9000"))
DATA_DIR = "/data"
LOG_PATH = "/logs/sender.log"

# Logger (text + JSON-friendly simple format)
logger = logging.getLogger("sender")
logger.setLevel(logging.INFO)
handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3)
formatter = logging.Formatter('%(asctime)s %(levelname)s sender %(message)s')
handler.setFormatter(formatter)
logger.addHandler(handler)
logger.addHandler(logging.StreamHandler(sys.stdout))

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(65536)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def send_file(filepath):
    filename = os.path.basename(filepath)
    filesize = os.path.getsize(filepath)
    logger.info(f"Preparing to send file={filename} size={filesize}")
    file_hash = sha256_file(filepath)
    logger.info(f"sha256={file_hash}")

    # Header: 2 bytes filename length (unsigned short, network byte order), filename bytes (utf-8), 8 bytes filesize (unsigned long long, network)
    filename_bytes = filename.encode("utf-8")
    filename_len = len(filename_bytes)
    header = struct.pack("!H", filename_len) + filename_bytes + struct.pack("!Q", filesize)

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        logger.info(f"Connecting to server {SERVER_HOST}:{SERVER_PORT}")
        s.connect((SERVER_HOST, SERVER_PORT))
        logger.info("Connected. Sending header...")
        s.sendall(header)
        sent = 0
        start = time.time()
        with open(filepath, "rb") as f:
            while True:
                chunk = f.read(CHUNK_SIZE)
                if not chunk:
                    break
                s.sendall(chunk)
                sent += len(chunk)
                # simple progress log every 1MB or end
                if sent % (1024*1024) < CHUNK_SIZE:
                    pct = sent * 100.0 / filesize if filesize else 100.0
                    logger.info(f"Progress: {sent}/{filesize} bytes ({pct:.2f}%)")
        elapsed = time.time() - start
        logger.info(f"Send complete. sent={sent} elapsed={elapsed:.2f}s speed={sent/elapsed if elapsed>0 else 0:.2f} B/s")
        # optionally wait for ack? spec didn't require ack; but we close socket
    return filename, filesize, file_hash

def find_file_to_send():
    # choose first file in /data (non-recursive), avoid hidden
    for fname in os.listdir(DATA_DIR):
        path = os.path.join(DATA_DIR, fname)
        if os.path.isfile(path) and not fname.startswith("."):
            return path
    return None

def main():
    logger.info("Sender started")
    fpath = find_file_to_send()
    if not fpath:
        logger.error(f"No file found in {DATA_DIR} to send. Place a test file there.")
        return
    try:
        filename, size, file_hash = send_file(fpath)
        logger.info(f"File {filename} sent successfully; sha256={file_hash}")
    except Exception as e:
        logger.exception(f"Error during send: {e}")

if __name__ == "__main__":
    main()
