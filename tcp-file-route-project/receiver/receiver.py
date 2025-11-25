#!/usr/bin/env python3
import os
import socket
import struct
import sys
import hashlib
import logging
from logging.handlers import RotatingFileHandler

LISTEN_HOST = os.environ.get("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "9001"))
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "4096"))
DATA_DIR = "/data"
LOG_PATH = "/logs/receiver.log"

logger = logging.getLogger("receiver")
logger.setLevel(logging.INFO)
handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=3)
handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s receiver %(message)s'))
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

def handle_conn(conn, addr):
    logger.info(f"Accepted connection from {addr}")
    try:
        raw = conn.recv(2)
        if len(raw) < 2:
            logger.error("Failed to read filename length")
            conn.close()
            return
        (fname_len,) = struct.unpack("!H", raw)
        fname = conn.recv(fname_len).decode("utf-8")
        raw_size = conn.recv(8)
        if len(raw_size) < 8:
            logger.error("Failed to read filesize")
            conn.close()
            return
        (filesize,) = struct.unpack("!Q", raw_size)
        logger.info(f"Receiving file: {fname} size={filesize} bytes")
        out_path = os.path.join(DATA_DIR, fname)
        received = 0
        with open(out_path, "wb") as f:
            while received < filesize:
                chunk = conn.recv(min(CHUNK_SIZE, filesize - received))
                if not chunk:
                    logger.error("Connection closed unexpectedly during receive")
                    break
                f.write(chunk)
                received += len(chunk)
                if received % (1024*1024) < CHUNK_SIZE:
                    logger.info(f"Progress: {received}/{filesize} bytes")
        logger.info(f"Receive finished: wrote {received} bytes to {out_path}")
        # verify size
        if received != filesize:
            logger.error(f"Size mismatch: expected {filesize} got {received}")
        else:
            # compute sha256
            file_hash = sha256_file(out_path)
            logger.info(f"Received file sha256={file_hash}")
    except Exception as e:
        logger.exception(f"Error in receiver: {e}")
    finally:
        try:
            conn.close()
        except:
            pass

def main():
    os.makedirs(DATA_DIR, exist_ok=True)
    logger.info(f"Receiver listening on {LISTEN_HOST}:{LISTEN_PORT}, writing to {DATA_DIR}")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((LISTEN_HOST, LISTEN_PORT))
        s.listen(5)
        while True:
            conn, addr = s.accept()
            handle_conn(conn, addr)

if __name__ == "__main__":
    main()
