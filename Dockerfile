FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 user
ENV HOME=/home/user PATH=/home/user/.local/bin:$PATH PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements-web.txt .
RUN pip install --no-cache-dir -r requirements-web.txt
RUN git clone https://github.com/pallets/click.git /app/click \
 && git -C /app/click checkout --quiet cf19179e8e2fd54c601378cec9e0d21bb12b6fb1 \
 && pip install --no-cache-dir -e /app/click
COPY . /app
RUN chown -R 1000:1000 /app
USER 1000
RUN git config --global --add safe.directory '*'
EXPOSE 7860
CMD ["sh", "-c", "uvicorn web.app:app --host 0.0.0.0 --port ${PORT:-7860}"]
