FROM python:3.11-slim

# বাংলা যুক্তাক্ষর (raqm) | ffmpeg | কালার ইমোজি
RUN apt-get update && apt-get install -y --no-install-recommends \
    libraqm0 libfreetype6 libharfbuzz0b libfribidi0 fonts-noto-core \
    fonts-noto-color-emoji ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

EXPOSE 7860
ENV STREAMLIT_SERVER_PORT=7860
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0
CMD ["streamlit", "run", "app.py", "--server.port=7860", "--server.address=0.0.0.0"]
