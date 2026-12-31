FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /work
COPY requirements-postgres.txt /tmp/requirements-postgres.txt
RUN python -m pip install --no-cache-dir -r /tmp/requirements-postgres.txt
CMD ["python", "-m", "warehouse", "demo"]
