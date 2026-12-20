
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt

COPY main.py .
COPY model.joblib .
COPY sentiment_pb2.py .
COPY sentiment_pb2_grpc.py .

USER 10001

EXPOSE 50051

CMD ["python", "-u", "main.py"]
