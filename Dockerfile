FROM python:3.11-slim

WORKDIR /app

# Copy application files and ensure non-root write access (for HF Spaces UID 1000)
COPY . /app/
RUN chmod -R a+rwX /app

# Environment variables
ENV PYTHONUNBUFFERED=1

EXPOSE 7860

CMD ["python", "bot.py"]
