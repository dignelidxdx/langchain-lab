FROM python:3.12-slim-bookworm
WORKDIR /studio
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV STREAMLIT_BROWSER_GATHER_USAGE_STATS=false PYTHONDONTWRITEBYTECODE=1
COPY . .
CMD ["streamlit","run","app.py","--server.address=0.0.0.0","--server.maxUploadSize=32"]
