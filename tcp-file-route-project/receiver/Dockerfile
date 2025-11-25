FROM python:3.11-slim
WORKDIR /app
COPY receiver.py /app/receiver.py
COPY entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates && rm -rf /var/lib/apt/lists/*
VOLUME ["/data", "/logs"]
CMD ["/app/entrypoint.sh"]
