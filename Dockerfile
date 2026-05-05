FROM python:3.11-slim

WORKDIR /app

COPY app/requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

RUN apt-get update && apt-get install -y curl && rm -rf /var/lib/apt/lists/*

COPY app/ .

RUN useradd -m appuser

USER appuser

EXPOSE 3000

CMD ["python", "main.py"]