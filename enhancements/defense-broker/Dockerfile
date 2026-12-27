FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py ./
RUN useradd -m -u 10002 bank
USER 10002
ENV PYTHONUNBUFFERED=1
EXPOSE 8000
CMD ["python", "app.py"]
