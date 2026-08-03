FROM python:3.11-slim

WORKDIR /app

# Install Python dependencies (pre-built wheels only, no gcc needed)
COPY requirements.txt .
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt 2>/dev/null || \
    pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Expose port
EXPOSE 8000

# Run the application
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
