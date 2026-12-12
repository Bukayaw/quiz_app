import os

import psycopg2
from psycopg2.extras import NamedTupleCursor
from fastapi import HTTPException
from dotenv import load_dotenv

load_dotenv()

def get_connection():
    try:
        return psycopg2.connect(
            host=os.getenv("PGHOST", "localhost"),
            port=int(os.getenv("PGPORT", "5432")),
            database=os.getenv("PGDATABASE", "StudentDB"),
            user=os.getenv("PGUSER", "postgres"),
            password=os.getenv("PGPASSWORD"),
            connect_timeout=5,
            cursor_factory=NamedTupleCursor,
        )

    except psycopg2.Error as exc:
        print("PostgreSQL connection error:", exc)

        raise HTTPException(
            status_code=503,
            detail=f"Cannot connect to PostgreSQL: {exc}"
        )