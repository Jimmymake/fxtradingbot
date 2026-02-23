# Trading bot - MetaApi / MetaTrader
FROM python:3.12-slim

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Application code
COPY config.py logger.py risk.py strategy.py multi_pair.py .
COPY advanced_strategies.py advanced_risk.py .
COPY trading_bot.py .

# Default config (override by mounting config.json or setting CONFIG_PATH)
COPY config.json .

# Logs written here if not mounted
RUN mkdir -p /app/logs

ENV PYTHONUNBUFFERED=1

# Run the bot (use --config /app/config.json or mount your config)
CMD ["python", "-u", "trading_bot.py", "--config", "/app/config.json"]
