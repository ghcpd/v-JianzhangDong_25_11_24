FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    tar \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY inputs.py .
COPY revised_programme.py .
COPY auto_test.py .

# Create .env file placeholder (should be mounted or provided)
RUN echo "THIRD_PARTY_API_KEY=your_api_key_here\nDB_PASSWORD=your_password_here\nJWT_SECRET=your_secret_here" > .env.example

# Run tests by default
CMD ["python", "auto_test.py"]
