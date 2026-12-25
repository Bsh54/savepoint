FROM python:3.12-slim

WORKDIR /app

COPY pyproject.toml README.md ./
COPY savepoint ./savepoint

RUN pip install --no-cache-dir .

EXPOSE 25565 8080

CMD ["savepoint", "dashboard"]
