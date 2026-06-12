FROM python:3.12-alpine

# Install build deps for potential C extensions, then clean up
RUN apk add --no-cache gcc musl-dev

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    apk del gcc musl-dev

COPY app.py .

# Persistent volume for the SQLite database
VOLUME ["/data"]

EXPOSE 5000

# Use gunicorn for a proper production server
CMD ["gunicorn", \
     "--bind", "0.0.0.0:5000", \
     "--workers", "2", \
     "--timeout", "30", \
     "--access-logfile", "-", \
     "--error-logfile", "-", \
     "app:app"]
