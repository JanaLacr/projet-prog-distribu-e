
import os
import psycopg

from psycopg.rows import dict_row


# Connexion a PostgreSQL
def get_connection():

    return psycopg.connect(
        host=os.getenv("DB_HOST", "postgres"),
        port=int(os.getenv("DB_PORT", "5432")),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        connect_timeout=5,
        row_factory=dict_row
    )


# Creation automatique des tables
def init_database():

    with get_connection() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                id TEXT PRIMARY KEY,
                author VARCHAR(100) NOT NULL,
                product VARCHAR(200) NOT NULL,
                comment TEXT NOT NULL,
                sentiment VARCHAR(20) NOT NULL,
                confidence DOUBLE PRECISION NOT NULL,
                created_at TIMESTAMPTZ NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS outbox (
                id TEXT PRIMARY KEY,
                payload JSONB NOT NULL,
                created_at TIMESTAMPTZ DEFAULT NOW(),
                published_at TIMESTAMPTZ
            )
        """)

    print(
        "Base PostgreSQL initialisee.",
        flush=True
    )
