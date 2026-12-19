FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 STREAMLIT_SERVER_ADDRESS=0.0.0.0
COPY requirements-lock.txt .
RUN pip install --no-cache-dir -r requirements-lock.txt && useradd --create-home gateway && mkdir data && chown gateway data
COPY backend backend
COPY frontend frontend
COPY .streamlit/config.toml .streamlit/config.toml
COPY main.py .
USER gateway
EXPOSE 8501
HEALTHCHECK --interval=30s --start-period=30s CMD python -c "import urllib.request as u; [u.urlopen('http://127.0.0.1:'+s,timeout=3).close() for s in ['8000/health','8501/_stcore/health']]"
CMD ["python","main.py"]
