FROM python:3.13-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1
ENV BUNDLE=bundles/sample_01_upstream_schema.json OUT=outputs/run
CMD ["sh", "-c", "python -m agent --bundle $BUNDLE --out $OUT"]
