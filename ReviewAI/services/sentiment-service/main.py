
import grpc
import joblib

from concurrent import futures
from pathlib import Path

import sentiment_pb2
import sentiment_pb2_grpc


# Chargement du modele Machine Learning
MODEL_PATH = Path(__file__).resolve().parent / "model.joblib"

model = joblib.load(MODEL_PATH)

print("Modele Machine Learning charge.", flush=True)


# Implementation du service gRPC
class SentimentService(
    sentiment_pb2_grpc.SentimentServiceServicer
):

    def AnalyzeSentiment(self, request, context):

        text = request.text.strip()

        if not text:
            context.abort(
                grpc.StatusCode.INVALID_ARGUMENT,
                "Le commentaire ne peut pas etre vide."
            )

        sentiment = model.predict([text])[0]

        probabilities = model.predict_proba([text])[0]

        confidence = float(max(probabilities))

        print(
            f"Sentiment : {sentiment} | "
            f"Confiance : {confidence:.2%}",
            flush=True
        )

        return sentiment_pb2.SentimentResponse(
            sentiment=sentiment,
            confidence=confidence
        )


# Demarrage du serveur gRPC
def serve():

    server = grpc.server(
        futures.ThreadPoolExecutor(max_workers=10)
    )

    sentiment_pb2_grpc.add_SentimentServiceServicer_to_server(
        SentimentService(),
        server
    )

    server.add_insecure_port("[::]:50051")

    server.start()

    print(
        "Sentiment Service gRPC demarre sur le port 50051",
        flush=True
    )

    server.wait_for_termination()


if __name__ == "__main__":
    serve()
