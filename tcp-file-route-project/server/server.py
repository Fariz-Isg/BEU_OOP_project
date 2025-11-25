#!/usr/bin/env python3
import os
import socket
import struct
import threading
import sys
import time
import logging
from logging.handlers import RotatingFileHandler

LISTEN_HOST = os.environ.get("LISTEN_HOST", "0.0.0.0")
LISTEN_PORT = int(os.environ.get("LISTEN_PORT", "9000"))
RECEIVER_HOST = os.environ.get("RECEIVER_HOST", "receiver")
RECEIVER_PORT = int(os.environ.get("RECEIVER_PORT", "9001"))
CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", "4096"))
LOG_PATH = "/logs/server.log"

logger = logging.getLogger("server")
logger.setLevel(logging.INFO)
handler = RotatingFileHandler(LOG_PATH, maxBytes=1_000_000, backupCount=5)
handler.setFormatter(logging.Formatter('%(asctime)s %(levelname)s server %(message)s'))
logger.addHandler(handler)
logger.addHandler(logging.StreamHandler(sys.stdout))

def forward_stream(src_sock, dst_sock, filesize, client_addr):
    """Read from src_sock and send to dst_sock while logging progress."""
    total = 0
    start = time.time()
    try:
        while total < filesize:
            chunk = src_sock.recv(min(CHUNK_SIZE, filesize - total))
            if not chunk:
                # connection closed prematurely
                logger.error(f"Connection closed by sender. expected {filesize}, got {total}")
                break
            dst_sock.sendall(chunk)
            total += len(chunk)
            if total % (1024*1024) < CHUNK_SIZE:
                pct = total * 100.0 / filesize if filesize else 100.0
                logger.info(f"Forward progress for {client_addr}: {total}/{filesize} bytes ({pct:.2f}%)")
        elapsed = time.time() - start
        logger.info(f"Forward complete for {client_addr}. forwarded={total} elapsed={elapsed:.2f}s")
    except Exception as e:
        logger.exception(f"Error forwarding stream: {e}")

def handle_client(conn, addr):
    logger.info(f"Accepted connection from {addr}")
    try:
        # read 2 bytes filename length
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
        logger.info(f"Header received from {addr}: filename={fname} filesize={filesize}")
        # connect to receiver
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as r:
            logger.info(f"Connecting to receiver at {RECEIVER_HOST}:{RECEIVER_PORT}")
            r.connect((RECEIVER_HOST, RECEIVER_PORT))
            # send same header to receiver
            header = struct.pack("!H", fname_len) + fname.encode("utf-8") + struct.pack("!Q", filesize)
            r.sendall(header)
            # forward the rest
            forward_stream(conn, r, filesize, addr)
    except Exception as e:
        logger.exception(f"Error handling client {addr}: {e}")
    finally:
        try:
            conn.close()
        except:
            pass
        logger.info(f"Connection closed: {addr}")

def main():
    logger.info(f"Server listening on {LISTEN_HOST}:{LISTEN_PORT}, forwarding to {RECEIVER_HOST}:{RECEIVER_PORT}")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((LISTEN_HOST, LISTEN_PORT))
        s.listen(5)
        while True:
            conn, addr = s.accept()
            t = threading.Thread(target=handle_client, args=(conn, addr))
            t.daemon = True
            t.start()

if __name__ == "__main__":
    main()
