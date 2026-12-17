# Local image with the backend, the browser portal and the CLI.
# Data, database, reports and .env are mounted at run time (see compose.yaml);
# .dockerignore keeps them out of the build context.

FROM python:3.15-slim-trixie AS build
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libsqlcipher-dev \
    && rm -rf /var/lib/apt/lists/*
# Pinned versions with hashes; pip refuses anything that does not match.
COPY requirements-lock.txt /tmp/requirements-lock.txt
RUN pip wheel --no-cache-dir --require-hashes --wheel-dir /wheels -r /tmp/requirements-lock.txt

FROM python:3.15-slim-trixie
# Debian trixie ships SQLCipher 4, the format a local installation creates.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libsqlcipher1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /wheels /wheels
RUN pip install --no-cache-dir --no-index /wheels/*.whl && rm -rf /wheels
# Fail the build unless the driver uses SQLCipher 4.
RUN python -c "import sqlcipher3, sys; v = sqlcipher3.connect(':memory:').execute('PRAGMA cipher_version').fetchone(); print('SQLCipher', v[0] if v else None); sys.exit(0 if v and v[0].startswith('4.') else 1)"

RUN useradd --uid 1000 --no-create-home --home-dir /tmp app
WORKDIR /app
COPY . /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOME=/tmp \
    API_HOST=0.0.0.0 \
    REPORT_DELIVERY=download \
    IB_INTEGRATIONS=false \
    IB_LIVE_ENABLED=false \
    IB_WEB_API_ENABLED=false
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
CMD ["python", "gui/backend/api.py"]
