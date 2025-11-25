FROM python:3.11-slim

WORKDIR /app

# Copy requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY inputs.py .
COPY revised_programme.py .
COPY auto_test.py .

# Set environment variables for secrets (should be overridden at runtime)
ENV THIRD_PARTY_API_KEY=""
ENV DB_PASSWORD=""
ENV JWT_SECRET=""

# Run the automated test by default
CMD ["python", "auto_test.py"]
