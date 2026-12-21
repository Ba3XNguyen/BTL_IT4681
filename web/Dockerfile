# Trang xem (Flask + hls.js) chạy trong container cho buổi trình diễn, để máy chạy
# chỉ cần Docker: docker compose --profile demo up -d --build
# Khi phát triển web, TV2 vẫn chạy Flask trực tiếp theo web/README.md.
FROM python:3.12.16-slim-trixie

WORKDIR /app
COPY requirements.txt web/requirements.txt
RUN pip install --no-cache-dir -r web/requirements.txt
COPY . web/

ENV PYTHONUNBUFFERED=1
EXPOSE 5000
CMD ["python", "-m", "flask", "--app", "web.app", "run", "--host", "0.0.0.0", "--port", "5000"]
