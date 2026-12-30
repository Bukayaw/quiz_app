
import psycopg2
from fastapi import APIRouter, HTTPException, Path, Query
from pydantic import BaseModel, Field

from database.connection import get_connection

router = APIRouter(prefix="/topics", tags=["Topics"])


class CreateTopic(BaseModel):
    topic_name: str = Field(min_length=1, max_length=100)


class TopicStatusUpdate(BaseModel):
    is_active: bool


# GET ALL TOPICS
@router.get("")
def get_topics(include_inactive: bool = Query(default=False)):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT "TopicId", "TopicName", "IsActive"
            FROM "Topics"
            WHERE (%s = TRUE OR "IsActive" = TRUE)
            ORDER BY "TopicName"
            """,
            (include_inactive,)
        )

        rows = cursor.fetchall()

        return {
            "topics": [
                {
                    "topic_id": row[0],
                    "topic_name": row[1],
                    "is_active": bool(row[2])
                }
                for row in rows
            ]
        }

    except psycopg2.Error as exc:
        print("Get topics database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve topics."
        )
    finally:
        connection.close()


# UPDATE TOPIC STATUS
@router.patch("/{topic_id}/status")
def update_topic_status(
    status: TopicStatusUpdate,
    topic_id: int = Path(gt=0)
):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            UPDATE "Topics"
            SET "IsActive" = %s
            WHERE "TopicId" = %s
            """,
            (status.is_active, topic_id)
        )

        if cursor.rowcount == 0:
            raise HTTPException(
                status_code=404,
                detail="Topic not found."
            )

        connection.commit()

        return {
            "message": (
                "Topic enabled successfully"
                if status.is_active
                else "Topic disabled successfully"
            ),
            "topic_id": topic_id,
            "is_active": status.is_active
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Update topic status database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to update topic status."
        )

    finally:
        connection.close()


# CREATE TOPIC
@router.post("", status_code=201)
def create_topic(topic: CreateTopic):

    topic_name = topic.topic_name.strip()

    if not topic_name:
        raise HTTPException(
            status_code=400,
            detail="Topic name cannot be empty."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicName" = %s AND "IsActive" = TRUE
            """,
            (topic_name,)
        )

        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="An active topic with this name already exists."
            )

        cursor.execute(
            """
            INSERT INTO "Topics" ("TopicName", "IsActive")
            VALUES (%s, TRUE)
            RETURNING "TopicId"
            """,
            (topic_name,)
        )

        result = cursor.fetchone()

        if result is None:
            raise HTTPException(
                status_code=500,
                detail="Topic creation did not return the new topic ID."
            )

        connection.commit()

        return {
            "message": "Topic created successfully",
            "topic_id": result[0],
            "topic_name": topic_name
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Create topic database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to create topic."
        )

    finally:
        connection.close()


# UPDATE TOPIC
@router.put("/{topic_id}")
def update_topic(topic: CreateTopic, topic_id: int = Path(gt=0)):

    topic_name = topic.topic_name.strip()

    if not topic_name:
        raise HTTPException(
            status_code=400,
            detail="Topic name cannot be empty."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicId" = %s AND "IsActive" = TRUE
            """,
            (topic_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Topic not found."
            )

        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicName" = %s
            AND "IsActive" = TRUE
            AND "TopicId" <> %s
            """,
            (topic_name, topic_id)
        )

        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="An active topic with this name already exists."
            )

        cursor.execute(
            """
            UPDATE "Topics"
            SET "TopicName" = %s
            WHERE "TopicId" = %s AND "IsActive" = TRUE
            """,
            (topic_name, topic_id)
        )

        connection.commit()

        return {
            "message": "Topic updated successfully",
            "topic_id": topic_id,
            "topic_name": topic_name
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Update topic database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to update topic."
        )

    finally:
        connection.close()


# DELETE (SOFT DELETE) TOPIC

# DELETE (PERMANENT DELETE) TOPIC
@router.delete("/{topic_id}")
def delete_topic(topic_id: int = Path(gt=0)):

    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Check whether the topic exists
        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicId" = %s
            """,
            (topic_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Topic not found."
            )

        # Permanently delete the topic
        cursor.execute(
            """
            DELETE FROM "Topics"
            WHERE "TopicId" = %s
            """,
            (topic_id,)
        )

        connection.commit()

        return {
            "message": "Topic permanently deleted successfully",
            "topic_id": topic_id
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Delete topic database error:", exc)

        # PostgreSQL foreign key violation
        if exc.pgcode == "23503":
            raise HTTPException(
                status_code=409,
                detail=(
                    "Cannot permanently delete this topic because "
                    "it is referenced by questions or exam records."
                )
            )

        raise HTTPException(
            status_code=500,
            detail="Failed to permanently delete topic."
        )

    finally:
        connection.close()

