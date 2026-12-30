FROM python:3.13-slim
WORKDIR /app
RUN pip install --no-cache-dir "scapy>=2.6,<3"
COPY attaque.py .
CMD ["python", "attaque.py"]
