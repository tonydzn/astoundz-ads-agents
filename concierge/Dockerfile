# Build from the repository root:  docker build -f concierge/Dockerfile -t astoundz-concierge .
FROM python:3.12-slim
WORKDIR /app
COPY concierge/requirements.txt concierge/requirements.txt
RUN pip install --no-cache-dir -r concierge/requirements.txt
COPY concierge/ concierge/
COPY tools/send_alert.py tools/send_alert.py
COPY tools/snapshot.py tools/snapshot.py
COPY tools/intraday_guard.py tools/intraday_guard.py
COPY config/alerts-catalog.json config/alerts-catalog.json
ENV PORT=8090
EXPOSE 8090
USER nobody
CMD ["python", "-m", "concierge.server"]
