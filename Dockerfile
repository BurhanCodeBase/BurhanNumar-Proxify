# syntax=docker/dockerfile:1
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Apply OS security fixes published after the base image was built.
# Trivy blocks the build on fixable HIGH/CRITICAL CVEs, so this keeps the
# image patched between upstream base-image rebuilds.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*  # nosemgrep

# Run as an unprivileged user
RUN groupadd --system app && useradd --system --gid app --no-create-home app

COPY requirements.txt .
# Install runtime dependencies, then remove pip itself: the running app does
# not need a package manager, and pip vendors an old setuptools
# (pkg_resources) that image scanners report as a HIGH CVE.
RUN pip install -r requirements.txt && pip uninstall -y pip

COPY app/ app/

USER app
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)" || exit 1

CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "app.main:create_app()"]
