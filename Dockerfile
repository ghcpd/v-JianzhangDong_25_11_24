FROM python:3.11-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy application and test files
COPY inputs.py revised_programme.py auto_test.py ./

# Default command runs the automated test
CMD ["python", "auto_test.py"]
