FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/

# .env 由 docker-compose 的 env_file 或 environment 注入，不复制到镜像中
# USE_MOCK_TOOLS=true 作为默认值，确保无外部 Key 时仍可运行

ENV USE_MOCK_TOOLS=true

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
