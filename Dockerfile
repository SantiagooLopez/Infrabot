FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY infra_bot/ infra_bot/
COPY data/ data/
RUN useradd --uid 10001 --create-home bot && mkdir /app/runtime && chown bot:bot /app/runtime
USER bot
CMD ["python", "-m", "infra_bot", "telegram"]
