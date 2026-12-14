FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml requirements.txt ./
COPY sentra ./sentra
RUN pip install --no-cache-dir . && useradd -m sentra && mkdir /data && chown sentra:sentra /data
USER sentra
ENV SENTRA_DB=/data/sentra.sqlite3
EXPOSE 8000
CMD ["uvicorn","sentra.api:create_app","--factory","--host","0.0.0.0","--port","8000"]
