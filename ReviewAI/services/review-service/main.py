
import os
import grpc
import redis
import psycopg
import threading

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from uuid import uuid4
from contextlib import asynccontextmanager
from psycopg.types.json import Jsonb

from database import get_connection, init_database

import sentiment_pb2
import sentiment_pb2_grpc


# Configuration gRPC
SENTIMENT_SERVICE_HOST = os.getenv(
    "SENTIMENT_SERVICE_HOST",
    "sentiment-service:50051"
)


# Configuration Redis
redis_client = redis.Redis(
    host=os.getenv("REDIS_HOST", "redis"),
    port=int(os.getenv("REDIS_PORT", "6379")),
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)

STREAM_NAME = "reviewai:events"

stop_event = threading.Event()


# Publication des evenements en attente
def publish_pending_events():

    while not stop_event.is_set():

        try:
            with get_connection() as conn:

                event = conn.execute("""
                    SELECT id, payload
                    FROM outbox
                    WHERE published_at IS NULL
                    ORDER BY created_at
                    LIMIT 1
                    FOR UPDATE SKIP LOCKED
                """).fetchone()

                if event:

                    event_id = redis_client.xadd(
                        STREAM_NAME,
                        event["payload"]
                    )

                    conn.execute("""
                        UPDATE outbox
                        SET published_at = NOW()
                        WHERE id = %s
                    """, (event["id"],))

            if event:
                print(
                    f"Evenement publie : {event_id}",
                    flush=True
                )
            else:
                stop_event.wait(1)

        except (psycopg.Error,
                redis.exceptions.RedisError) as error:

            print(
                f"Publication differee : {error}",
                flush=True
            )

            stop_event.wait(5)


# Initialisation de l'application
@asynccontextmanager
async def lifespan(app: FastAPI):

    init_database()

    stop_event.clear()

    worker = threading.Thread(
        target=publish_pending_events,
        daemon=True
    )

    worker.start()

    yield

    stop_event.set()
    worker.join(timeout=10)


app = FastAPI(
    title="ReviewAI - Review Service",
    version="1.3.0",
    description="Gestion persistante et analyse des avis",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan
)


class ReviewCreate(BaseModel):

    author: str = Field(
        min_length=1,
        max_length=100
    )

    product: str = Field(
        min_length=1,
        max_length=200
    )

    comment: str = Field(
        min_length=1,
        max_length=5000
    )


# Gestion des erreurs PostgreSQL
@app.exception_handler(psycopg.Error)
async def database_error(request, exc):

    print(f"Erreur PostgreSQL : {exc}", flush=True)

    return JSONResponse(
        status_code=503,
        content={
            "detail": "Base de donnees indisponible"
        }
    )


# Analyse du sentiment via gRPC
def analyze_sentiment(text):

    try:
        with grpc.insecure_channel(
            SENTIMENT_SERVICE_HOST
        ) as channel:

            stub = sentiment_pb2_grpc.SentimentServiceStub(
                channel
            )

            response = stub.AnalyzeSentiment(
                sentiment_pb2.SentimentRequest(text=text),
                timeout=10
            )

            return {
                "sentiment": response.sentiment,
                "confidence": response.confidence
            }

    except grpc.RpcError as error:

        if error.code() == grpc.StatusCode.INVALID_ARGUMENT:

            raise HTTPException(
                status_code=422,
                detail="Commentaire invalide"
            )

        raise HTTPException(
            status_code=503,
            detail="Service d'analyse indisponible"
        )


@app.get("/")
def home():

    return {
        "application": "ReviewAI",
        "service": "review-service",
        "version": "1.3.0",
        "database": "PostgreSQL",
        "status": "running"
    }


@app.get("/api/health")
def health():

    return {"status": "healthy"}


@app.get("/api/ready")
def readiness():

    with get_connection() as conn:
        conn.execute("SELECT 1")

    return {"status": "ready"}


# Creation et analyse d'un avis
@app.post("/api/reviews", status_code=201)
def create_review(review: ReviewCreate):

    analysis = analyze_sentiment(review.comment)

    review_id = str(uuid4())

    new_review = {
        "id": review_id,
        "author": review.author,
        "product": review.product,
        "comment": review.comment,
        "sentiment": analysis["sentiment"],
        "confidence": analysis["confidence"],
        "created_at": datetime.now(
            timezone.utc
        ).isoformat()
    }

    event = {
        "event": "review.analyzed",
        "review_id": review_id,
        "product": review.product,
        "sentiment": analysis["sentiment"],
        "confidence": str(analysis["confidence"]),
        "created_at": new_review["created_at"]
    }

    # Transaction SQL : avis + evenement
    with get_connection() as conn:

        conn.execute("""
            INSERT INTO reviews (
                id, author, product, comment,
                sentiment, confidence, created_at
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s
            )
        """, (
            new_review["id"],
            new_review["author"],
            new_review["product"],
            new_review["comment"],
            new_review["sentiment"],
            new_review["confidence"],
            new_review["created_at"]
        ))

        conn.execute("""
            INSERT INTO outbox (id, payload)
            VALUES (%s, %s)
        """, (
            review_id,
            Jsonb(event)
        ))

    print(
        f"Avis sauvegarde dans PostgreSQL : {review_id}",
        flush=True
    )

    return new_review


# Consultation de tous les avis
@app.get("/api/reviews")
def get_reviews():

    with get_connection() as conn:

        return conn.execute("""
            SELECT *
            FROM reviews
            ORDER BY created_at DESC
        """).fetchall()


# Consultation d'un avis
@app.get("/api/reviews/{review_id}")
def get_review(review_id: str):

    with get_connection() as conn:

        review = conn.execute("""
            SELECT *
            FROM reviews
            WHERE id = %s
        """, (review_id,)).fetchone()

    if not review:

        raise HTTPException(
            status_code=404,
            detail="Avis introuvable"
        )

    return review


# Suppression d'un avis
@app.delete("/api/reviews/{review_id}")
def delete_review(review_id: str):

    with get_connection() as conn:

        result = conn.execute("""
            DELETE FROM reviews
            WHERE id = %s
        """, (review_id,))

        deleted = result.rowcount

    if deleted == 0:

        raise HTTPException(
            status_code=404,
            detail="Avis introuvable"
        )

    return {"message": "Avis supprime"}
