
import os
import pyodbc
from fastapi import HTTPException

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    if not DATABASE_URL:
        raise HTTPException(
            status_code=500,
            detail="DATABASE_URL environment variable is not configured"
        )

    try:
        return pyodbc.connect(DATABASE_URL, timeout=10)
    except pyodbc.Error as exc:
        print("Database connection error:", exc)
        raise HTTPException(
            status_code=503,
            detail="Cannot connect to the database."
        ) from exc
