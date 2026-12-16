FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir flask gunicorn requests onvif-zeep boto3 paho-mqtt
COPY server.py recorder.py detector.py notifier.py tracking.py index.html /app/
CMD ["gunicorn","--bind","0.0.0.0:8080","--workers","2","--threads","4","server:app"]
