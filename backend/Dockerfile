# Multi-stage build: build-essential (needed to build some wheels) and pip's
# download/build cache only exist in the builder stage. torch/
# sentence-transformers ship precompiled wheels, so the final image needs no
# compiler at all -- just the already-built virtualenv copied over.
FROM python:3.10-slim AS builder

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip and install torch first (CPU version) to avoid huge downloads
RUN pip install --no-cache-dir --upgrade pip
RUN pip install --no-cache-dir --default-timeout=100 torch --index-url https://download.pytorch.org/whl/cpu

# Install remaining requirements
RUN pip install --no-cache-dir --default-timeout=100 -r requirements.txt


FROM python:3.10-slim AS final

WORKDIR /app

COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy the application (see .dockerignore for what's excluded -- tests,
# local chroma_db/aspirehub.db, caches, etc.)
COPY . .

# Expose the port FastAPI runs on
EXPOSE 8000

# Command to run the application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
