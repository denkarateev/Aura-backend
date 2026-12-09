FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY main.py .
COPY seed_demo_content.py .
COPY seed_tobacco_brands_2026_05_25.py .
COPY seed_tobacco_brands_2026_05_25.json .
COPY seed_mix_templates_2026_05_25.py .
COPY README.md .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
