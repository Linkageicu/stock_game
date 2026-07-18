FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEMO_MODE=true \
    MYSQL_HOST=192.168.186.128 \
    MYSQL_PORT=3306 \
    MYSQL_USER=root \
    MYSQL_PASSWORD=root \
    MYSQL_DATABASE=stock_game

WORKDIR /app

COPY backend/requirements-docker.txt ./backend/
RUN pip install --no-cache-dir -r backend/requirements-docker.txt

COPY . .

WORKDIR /app/backend

RUN mkdir -p cache data database

EXPOSE 5000

CMD ["python", "app.py"]
