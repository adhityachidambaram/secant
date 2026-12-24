# Two images from one file:
#   docker build -t secant .                       the service and the command line, nothing that is only for development
#   docker build -t secant-test --target test .    the same code with the tests and the benchmark; runs scripts/run_all.sh
FROM python:3.13-slim AS app
WORKDIR /app
# git: Secant reads a project's history with it, never writes
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --uid 10001 secant && mkdir -p /data && chown secant /data
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 SECANT_DATA=/data
USER secant
VOLUME /data
EXPOSE 8460
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen(u.Request('http://127.0.0.1:8460/api/health', headers={'Host': 'localhost'}), timeout=4)"]
CMD ["python", "-m", "service", "serve", "--host", "0.0.0.0"]

FROM app AS test
USER root
# node runs the tests of the console's own code
RUN apt-get update && apt-get install -y --no-install-recommends nodejs && rm -rf /var/lib/apt/lists/* \
    && pip install --no-cache-dir -r requirements-dev.txt && chown -R secant /app
USER secant
CMD ["sh", "scripts/run_all.sh"]

# the last stage is what a plain `docker build` makes: the service, not the tests
FROM app
