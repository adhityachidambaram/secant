FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
# One command: docker build -t secant . && docker run --rm -v "$PWD/outputs:/app/outputs" secant
# One bundle instead: docker run --rm secant python -m agent --bundle bundles/sample_01_upstream_schema.json --out outputs/run
CMD ["sh", "scripts/run_all.sh"]
