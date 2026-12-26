FROM python:3.12.12-slim-bookworm
ARG INSTALL_CLAMAV=0
RUN if [ "$INSTALL_CLAMAV" = 1 ]; then \
      apt-get update && apt-get install -y --no-install-recommends clamav && \
      rm -rf /var/lib/apt/lists/*; \
    fi
WORKDIR /app
COPY dna/ /app/dna/
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
