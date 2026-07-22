FROM python:3.13-slim

WORKDIR /app

RUN pip install uv

COPY pyproject.toml ./
RUN uv sync --no-group dev

RUN mkdir -p /app/data

COPY . .

ENV TZ=Asia/Shanghai
CMD ["uv", "run", "python", "run.py"]
