FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements_v3.txt .
RUN pip install --no-cache-dir -r requirements_v3.txt

COPY ultimate_whale_tracker_v3.py .

ENV PYTHONUNBUFFERED=1

CMD ["python", "ultimate_whale_tracker_v3.py"]
