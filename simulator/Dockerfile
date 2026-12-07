FROM python:3.12-slim

WORKDIR /simulator
RUN pip install --no-cache-dir httpx==0.28.1
COPY simulate.py .
ENTRYPOINT ["python", "simulate.py"]
