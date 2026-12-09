FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=0 \
    DJANGO_DB_PATH=/app/data/db.sqlite3

WORKDIR /app

# 依赖单独一层，改代码不用重装
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN mkdir -p /app/data && python manage.py collectstatic --noinput

EXPOSE 8000

# 注意：SSE 是长连接，sync worker 会被占住，演示环境 3 个够用；
# 生产建议换成 uvicorn（ASGI）或 gunicorn + gevent。
CMD ["gunicorn", "config.wsgi:application", \
     "--bind", "0.0.0.0:8000", \
     "--workers", "3", \
     "--timeout", "120", \
     "--access-logfile", "-"]
