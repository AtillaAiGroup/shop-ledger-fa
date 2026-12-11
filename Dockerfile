FROM python:3.12-slim

WORKDIR /app
COPY . .
RUN pip install --no-cache-dir .

ENV ATILLAI_SHOP_DB=/data/shop-ledger.db
VOLUME ["/data"]
EXPOSE 8000

# Seed demo data on first run (no-op if the database already has data), then serve.
CMD ["sh", "-c", "atillai-shop demo && atillai-shop serve --host 0.0.0.0 --port 8000"]
