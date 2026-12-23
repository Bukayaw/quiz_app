import psycopg2
from fastapi import APIRouter, HTTPException, Path, Query

from database.connection import get_connection
from schemas.question import QuestionCreate

router = APIRouter(prefix="/questions", tags=["Questions"])


def validate_question(question: QuestionCreate) -> None:
    if len(question.options) != 4:
        raise HTTPException(
            status_code=400,
            detail="Exactly four options are required.",
        )

    labels = [option.label for option in question.options]
    if len(set(labels)) != 4 or set(labels) != {"A", "B", "C", "D"}:
        raise HTTPException(
            status_code=400,
            detail="Options must have unique labels A, B, C, and D.",
        )

    if not question.question_text.strip():
        raise HTTPException(
            status_code=400,
            detail="Question text cannot be empty.",
        )

    if any(not option.text.strip() for option in question.options):
        raise HTTPException(
            status_code=400,
            detail="Option text cannot be empty.",
        )

    if sum(option.is_correct for option in question.options) != 1:
        raise HTTPException(
            status_code=400,
            detail="Exactly one option must be correct.",
        )


@router.get("")
def get_questions(
    topic_id: int | None = Query(default=None, gt=0),
    topic: str | None = Query(default=None),
):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        sql = """
            SELECT
                q."QuestionId",
                q."TopicId",
                q."QuestionText",
                q."CreatedAt",
                t."TopicName"
            FROM "Questions" AS q
            INNER JOIN "Topics" AS t
                ON q."TopicId" = t."TopicId"
            WHERE q."IsActive" = TRUE
            AND t."IsActive" = TRUE
        """
        params = []

        if topic_id is not None:
            sql += ' AND q."TopicId" = %s'
            params.append(topic_id)

        if topic:
            sql += ' AND t."TopicName" = %s'
            params.append(topic.strip())

        sql += ' ORDER BY q."QuestionId"'
        cursor.execute(sql, tuple(params))
        rows = cursor.fetchall()

        questions = []
        for row in rows:
            cursor.execute(
                """
                SELECT
                    "OptionId",
                    "OptionLabel",
                    "OptionText",
                    "IsCorrect"
                FROM "Question Options"
                WHERE "QuestionId" = %s
                ORDER BY "OptionLabel"
                """,
                (row.QuestionId,),
            )
            options = cursor.fetchall()

            questions.append(
                {
                    "question_id": row.QuestionId,
                    "topic_id": row.TopicId,
                    "topic_name": row.TopicName,
                    "question_text": row.QuestionText,
                    "created_at": (
                        row.CreatedAt.isoformat() if row.CreatedAt else None
                    ),
                    "options": [
                        {
                            "option_id": option.OptionId,
                            "label": option.OptionLabel.strip(),
                            "text": option.OptionText,
                            "is_correct": bool(option.IsCorrect),
                        }
                        for option in options
                    ],
                }
            )

        return {"questions": questions}

    except psycopg2.Error as exc:
        print("Get questions database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve questions.",
        )
    finally:
        connection.close()


@router.post("", status_code=201)
def create_question(question: QuestionCreate):
    validate_question(question)
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicId" = %s AND "IsActive" = TRUE
            """,
            (question.topic_id,),
        )
        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Topic not found or inactive.",
            )

        cursor.execute(
            """
            INSERT INTO "Questions" ("TopicId", "QuestionText")
            VALUES (%s, %s)
            RETURNING "QuestionId"
            """,
            (question.topic_id, question.question_text.strip()),
        )
        question_id = cursor.fetchone().QuestionId

        for option in question.options:
            cursor.execute(
                """
                INSERT INTO "Question Options"
                    ("QuestionId", "OptionLabel", "OptionText", "IsCorrect")
                VALUES (%s, %s, %s, %s)
                """,
                (
                    question_id,
                    option.label,
                    option.text.strip(),
                    option.is_correct,
                ),
            )

        connection.commit()
        return {
            "message": "Question created successfully",
            "question_id": question_id,
            "topic_id": question.topic_id,
        }

    except HTTPException:
        connection.rollback()
        raise
    except psycopg2.Error as exc:
        connection.rollback()
        print("Create question database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to save the question and options.",
        )
    finally:
        connection.close()


@router.put("/{question_id}")
def update_question(
    question_id: int = Path(gt=0),
    question: QuestionCreate = ...,
):
    validate_question(question)
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT "QuestionId"
            FROM "Questions"
            WHERE "QuestionId" = %s AND "IsActive" = TRUE
            """,
            (question_id,),
        )
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Question not found.")

        cursor.execute(
            """
            SELECT "TopicId"
            FROM "Topics"
            WHERE "TopicId" = %s AND "IsActive" = TRUE
            """,
            (question.topic_id,),
        )
        if cursor.fetchone() is None:
            raise HTTPException(
                status_code=404,
                detail="Topic not found or inactive.",
            )

        cursor.execute(
            """
            UPDATE "Questions"
            SET "TopicId" = %s, "QuestionText" = %s
            WHERE "QuestionId" = %s
            """,
            (question.topic_id, question.question_text.strip(), question_id),
        )

        for option in question.options:
            cursor.execute(
                """
                UPDATE "Question Options"
                SET "OptionText" = %s, "IsCorrect" = %s
                WHERE "QuestionId" = %s AND "OptionLabel" = %s
                """,
                (
                    option.text.strip(),
                    option.is_correct,
                    question_id,
                    option.label,
                ),
            )
            if cursor.rowcount == 0:
                cursor.execute(
                    """
                    INSERT INTO "Question Options"
                        ("QuestionId", "OptionLabel", "OptionText", "IsCorrect")
                    VALUES (%s, %s, %s, %s)
                    """,
                    (
                        question_id,
                        option.label,
                        option.text.strip(),
                        option.is_correct,
                    ),
                )

        connection.commit()
        return {"message": "Question updated successfully"}

    except HTTPException:
        connection.rollback()
        raise
    except psycopg2.Error as exc:
        connection.rollback()
        print("Update question database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to update the question and options.",
        )
    finally:
        connection.close()


@router.delete("/{question_id}")
def delete_question(question_id: int = Path(gt=0)):
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE "Questions"
            SET "IsActive" = FALSE
            WHERE "QuestionId" = %s AND "IsActive" = TRUE
            """,
            (question_id,),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Question not found.")

        connection.commit()
        return {"message": "Question deleted successfully"}

    except HTTPException:
        connection.rollback()
        raise
    except psycopg2.Error as exc:
        connection.rollback()
        print("Delete question database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to delete the question.",
        )
    finally:
        connection.close()
