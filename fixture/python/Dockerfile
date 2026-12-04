FROM python:3.12-slim
WORKDIR /app
COPY app.py .
USER 65534
EXPOSE 8000
HEALTHCHECK CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/')"]
CMD ["python", "-u", "app.py"]
