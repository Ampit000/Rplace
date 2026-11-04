FROM python:3.12-slim-bookworm

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . ./check_byte/

ENV PYTHONPATH=/app

CMD ["python", "-m", "check_byte.checker"]
