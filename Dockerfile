FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt && useradd --system --uid 10001 appuser
COPY app.py ./
USER appuser
ENV PORT=8000
EXPOSE 8000
CMD ["python", "app.py"]
