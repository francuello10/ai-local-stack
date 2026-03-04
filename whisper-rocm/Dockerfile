FROM python:3.10-slim

# Install system dependencies needed for audio processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    libsndfile1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Upgrade pip
RUN pip install --no-cache-dir --upgrade pip

# Install PyTorch with ROCm support directly to save HUGE amounts of space
# This avoids downloading the bloated 60GB AMD dev container.
RUN pip install --no-cache-dir torch torchaudio --index-url https://download.pytorch.org/whl/rocm6.2.4

# Install the rest of the dependencies
RUN pip install --no-cache-dir fastapi uvicorn python-multipart transformers soundfile

# Copy the server script
WORKDIR /app
COPY main.py /app/main.py

# Expose port 8000
EXPOSE 8000

# Start Uvicorn server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]

