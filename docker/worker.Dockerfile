FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
  ffmpeg \
  && rm -rf /var/lib/apt/lists/*

COPY apps/worker/pyproject.toml ./
RUN pip install --no-cache-dir -e .

COPY apps/worker/app ./app

VOLUME ["/data/audio"]

CMD ["python", "-m", "app.worker"]
