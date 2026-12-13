FROM python:3.11-slim
WORKDIR /app
RUN pip install --no-cache-dir uv
COPY pyproject.toml .python-version ./
RUN uv sync --no-dev
COPY src ./src
COPY data ./data
ENV PYTHONPATH=/app
EXPOSE 8501
CMD ["uv","run","--no-sync","streamlit","run","src/app.py","--server.address=0.0.0.0","--server.port=8501"]
