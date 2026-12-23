
import os
from pathlib import Path

import psycopg
from fastapi import HTTPException
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env", override=True)
DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    if not DATABASE_URL:
        raise HTTPException(
            status_code=500,
            detail="DATABASE_URL environment variable is not configured"
        )

    try:
        return psycopg.connect(DATABASE_URL, connect_timeout=10)
    except psycopg.Error as exc:
        print("PostgreSQL connection error:", exc)
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to PostgreSQL database"
        ) from exc
