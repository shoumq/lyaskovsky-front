FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && mkdir /state \
    && chown 10001:10001 /state
RUN apt-get update && apt-get install -y --no-install-recommends fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
COPY cabinet ./cabinet
COPY alembic.ini .
COPY consultant ./consultant
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["sh","-c","python -m cabinet.cli migrate && exec \"$@\"","--"]
CMD ["uvicorn", "consultant.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--no-access-log", "--no-proxy-headers", "--limit-concurrency", "64", "--timeout-keep-alive", "5"]
