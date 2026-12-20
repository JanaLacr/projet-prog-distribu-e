
import os
import json
import redis
import threading

from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException


# Configuration Redis
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

STREAM_NAME = "reviewai:events"
GROUP_NAME = "notification-group"
CONSUMER_NAME = "notification-worker"
NOTIFICATIONS_KEY = "reviewai:notifications"

redis_client = redis.Redis(
    host=REDIS_HOST,
    port=REDIS_PORT,
    decode_responses=True,
    socket_connect_timeout=5,
    socket_timeout=5
)

stop_event = threading.Event()


# Creation du groupe de consommateurs
def create_consumer_group():

    try:
        redis_client.xgroup_create(
            STREAM_NAME,
            GROUP_NAME,
            id="0",
            mkstream=True
        )

        print("Groupe de consommateurs cree.", flush=True)

    except redis.exceptions.ResponseError as error:

        if "BUSYGROUP" not in str(error):
            raise


# Traitement d'un evenement
def process_event(event_id, event):

    sentiment = event.get("sentiment")
    review_id = event.get("review_id")

    print(
        f"Evenement recu : {event_id} | "
        f"Sentiment : {sentiment}",
        flush=True
    )

    if (
        event.get("event") == "review.analyzed"
        and sentiment == "negative"
        and review_id
    ):

        notification = {
            "id": review_id,
            "review_id": review_id,
            "product": event.get("product", ""),
            "type": "negative_review",
            "message": "Un avis client negatif a ete detecte.",
            "sentiment": "negative",
            "confidence": float(event.get("confidence", 0)),
            "created_at": datetime.now(
                timezone.utc
            ).isoformat()
        }

        # Eviter les notifications en double
        created = redis_client.hsetnx(
            NOTIFICATIONS_KEY,
            review_id,
            json.dumps(notification)
        )

        if created:
            print(
                f"ALERTE : avis negatif {review_id}",
                flush=True
            )

    # Confirmation du traitement
    redis_client.xack(
        STREAM_NAME,
        GROUP_NAME,
        event_id
    )


# Ecoute des evenements Redis
def consume_events():

    while not stop_event.is_set():

        try:
            create_consumer_group()

            while not stop_event.is_set():

                # Recuperation des evenements non acquittes
                pending = redis_client.xreadgroup(
                    groupname=GROUP_NAME,
                    consumername=CONSUMER_NAME,
                    streams={STREAM_NAME: "0"},
                    count=10
                )

                messages = (
                    pending[0][1] if pending else []
                )

                if not messages:

                    # Recuperation des nouveaux evenements
                    events = redis_client.xreadgroup(
                        groupname=GROUP_NAME,
                        consumername=CONSUMER_NAME,
                        streams={STREAM_NAME: ">"},
                        count=10,
                        block=2000
                    )

                    messages = (
                        events[0][1] if events else []
                    )

                for event_id, event in messages:

                    process_event(event_id, event)

        except (redis.exceptions.RedisError, ValueError) as error:

            print(
                f"Erreur consommateur : {error}",
                flush=True
            )

            stop_event.wait(5)


# Demarrage du consommateur en arriere-plan
@asynccontextmanager
async def lifespan(app: FastAPI):

    stop_event.clear()

    worker = threading.Thread(
        target=consume_events,
        daemon=True
    )

    worker.start()

    print("Notification Service demarre.", flush=True)

    yield

    stop_event.set()
    worker.join(timeout=6)


app = FastAPI(
    title="ReviewAI - Notification Service",
    version="1.0.0",
    description="Microservice de gestion des alertes clients",
    docs_url="/api/notifications/docs",
    openapi_url="/api/notifications/openapi.json",
    lifespan=lifespan
)


@app.get("/api/notifications/health")
def health():

    try:
        redis_client.ping()

        return {"status": "healthy"}

    except redis.exceptions.RedisError:

        raise HTTPException(
            status_code=503,
            detail="Redis indisponible"
        )


@app.get("/api/notifications")
def get_notifications():

    notifications = [
        json.loads(value)
        for value in redis_client.hvals(NOTIFICATIONS_KEY)
    ]

    return sorted(
        notifications,
        key=lambda item: item["created_at"],
        reverse=True
    )


@app.get("/api/notifications/count")
def count_notifications():

    return {
        "total": redis_client.hlen(NOTIFICATIONS_KEY)
    }
