# Image for the Library Management System web application.

# 1. Base image: a small official Python image.
FROM python:3.12-slim

# 2. Python settings: no .pyc files, and logs go straight to `docker logs`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# 3. All following commands run inside /app in the container.
WORKDIR /app

# 4. Install dependencies first. This layer is cached and only rebuilt
#    when requirements.txt changes, which makes rebuilds fast.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 5. Copy the application code.
COPY app ./app
COPY wsgi.py .

# 6. Don't run as root inside the container.
RUN useradd --create-home --uid 1000 appuser
USER appuser

# 7. Document the port the app listens on (mapped to the host in compose.yaml).
EXPOSE 5000

# 8. Docker checks this every 30 s; `docker ps` shows "healthy" or "unhealthy".
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:5000/health').status == 200 else 1)"

# 9. Start the app with Gunicorn, a production web server.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
