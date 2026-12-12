FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && python -c "import tiktoken; tiktoken.get_encoding('cl100k_base')" && useradd -m -u 10001 appuser
ENV TIKTOKEN_CACHE_DIR=/tmp/data-gym-cache
COPY backend ./backend
USER appuser
EXPOSE 8000
CMD ["sh","-c","uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
