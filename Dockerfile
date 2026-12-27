FROM python:3.12-slim
WORKDIR /app
COPY EmotiSense.html /app/public/index.html
USER 65534:65534
EXPOSE 8080
CMD ["python", "-B", "-m", "http.server", "8080", "--bind", "0.0.0.0", "--directory", "/app/public"]
