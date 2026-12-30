
import os
from pathlib import Path

import psycopg
from psycopg.conninfo import make_conninfo
from fastapi import HTTPException
from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
load_dotenv(BACKEND_DIR / ".env", override=True)
load_dotenv(PROJECT_ROOT / ".env", override=True)


def get_connection():
    try:
        database_url = os.getenv("DATABASE_URL")
        if database_url:
            return psycopg.connect(database_url, connect_timeout=15)

        required_vars = {
            "PGDATABASE": os.getenv("PGDATABASE"),
            "PGHOST": os.getenv("PGHOST"),
            "PGUSER": os.getenv("PGUSER"),
            "PGPASSWORD": os.getenv("PGPASSWORD"),
        }

        missing_vars = [
            name for name, value in required_vars.items()
            if not value
        ]

        if missing_vars:
            raise HTTPException(
                status_code=500,
                detail=f"Missing database settings: {', '.join(missing_vars)}"
            )

        conninfo = make_conninfo(
            dbname=os.getenv("PGDATABASE"),
            host=os.getenv("PGHOST"),
            user=os.getenv("PGUSER"),
            password=os.getenv("PGPASSWORD"),
            port=int(os.getenv("PGPORT", "5432")),
            sslmode=os.getenv("PGSSLMODE", "require")
        )

        return psycopg.connect(
            conninfo,
            connect_timeout=15
        )

    except HTTPException:
        raise

    except (psycopg.Error, ValueError) as exc:
        print("PostgreSQL connection error:", exc)

        raise HTTPException(
            status_code=503,
            detail="Cannot connect to PostgreSQL database"
        ) from exc
