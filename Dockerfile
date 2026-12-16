FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir flask gunicorn requests onvif-zeep
COPY server.py index.html /app/
CMD ["gunicorn","--bind","0.0.0.0:8080","--workers","2","--threads","4","server:app"]
