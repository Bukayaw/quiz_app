
import psycopg2
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from database.connection import get_connection

router = APIRouter(prefix="/results", tags=["Results"])


class StartExamRequest(BaseModel):
    user_id: int = Field(gt=0)
    topic_id: int = Field(gt=0)
    question_ids: list[int] = Field(min_length=1, max_length=200)


class SubmittedAnswer(BaseModel):
    question_id: int = Field(gt=0)
    selected_option_id: int | None = Field(default=None, gt=0)


class CompleteExamRequest(BaseModel):
    user_id: int = Field(gt=0)
    duration_seconds: int = Field(ge=0)
    answers: list[SubmittedAnswer] = Field(min_length=1, max_length=200)


class ResultReleaseUpdate(BaseModel):
    is_released: bool


class AbandonExamRequest(BaseModel):
    user_id: int = Field(gt=0)


# START EXAM
@router.post("/start", status_code=201)
def start_exam(request: StartExamRequest):

    if len(set(request.question_ids)) != len(request.question_ids):
        raise HTTPException(
            status_code=400,
            detail="Question IDs must be unique."
        )

    if any(question_id <= 0 for question_id in request.question_ids):
        raise HTTPException(
            status_code=400,
            detail="Question IDs must be positive."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")

        cursor.execute(
            'SELECT "UserId" FROM "Users" WHERE "UserId" = %s',
            (request.user_id,)
        )

        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="Student not found.")

        cursor.execute(
            """
            SELECT "TopicName"
            FROM "Topics"
            WHERE "TopicId" = %s
                AND "IsActive" = TRUE
                AND "IsDeleted" = FALSE
            """,
            (request.topic_id,)
        )

        topic = cursor.fetchone()

        if topic is None:
            raise HTTPException(status_code=404, detail="Topic not found.")

        placeholders = ", ".join("%s" for _ in request.question_ids)

        cursor.execute(
            f"""
            SELECT "QuestionId"
            FROM "Questions"
            WHERE "TopicId" = %s
                AND "IsActive" = TRUE
                AND "QuestionId" IN ({placeholders})
            """,
            (request.topic_id, *request.question_ids)
        )

        valid_question_ids = {row[0] for row in cursor.fetchall()}

        if valid_question_ids != set(request.question_ids):
            raise HTTPException(
                status_code=400,
                detail="One or more exam questions are invalid or inactive."
            )

        cursor.execute(
            """
            SELECT "ExamId"
            FROM "Exams"
            WHERE "TopicId" = %s AND "IsActive" = TRUE
            ORDER BY "ExamId"
            LIMIT 1
            FOR UPDATE
            """,
            (request.topic_id,)
        )

        exam = cursor.fetchone()

        if exam is None:
            exam_name = f"{topic[0]} Quiz"[:150]

            cursor.execute(
                """
                INSERT INTO "Exams"
                    ("TopicId", "ExamName", "DurationMinutes",
                     "TotalQuestions", "PassMark")
                VALUES (%s, %s, 5, %s, 50)
                RETURNING "ExamId"
                """,
                (request.topic_id, exam_name, len(request.question_ids))
            )

            exam_id = cursor.fetchone()[0]

        else:
            exam_id = exam[0]

            cursor.execute(
                """
                UPDATE "Exams"
                SET "TotalQuestions" = %s
                WHERE "ExamId" = %s
                """,
                (len(request.question_ids), exam_id)
            )

        cursor.execute(
            'SELECT "QuestionId" FROM "Exam Questions" WHERE "ExamId" = %s',
            (exam_id,)
        )

        exam_question_ids = {row[0] for row in cursor.fetchall()}

        cursor.execute(
            """
            SELECT COALESCE(MAX("QuestionOrder"), 0)
            FROM "Exam Questions"
            WHERE "ExamId" = %s
            """,
            (exam_id,)
        )

        next_order = cursor.fetchone()[0]

        for question_id in request.question_ids:
            if question_id not in exam_question_ids:
                next_order += 1

                cursor.execute(
                    """
                    INSERT INTO "Exam Questions"
                        ("ExamId", "QuestionId", "QuestionOrder")
                    VALUES (%s, %s, %s)
                    """,
                    (exam_id, question_id, next_order)
                )

        cursor.execute(
            """
            INSERT INTO "Exam Results"
                ("UserId", "ExamId", "Score", "TotalQuestions", "Status")
            VALUES (%s, %s, 0, %s, 'InProgress')
            RETURNING "ResultId"
            """,
            (request.user_id, exam_id, len(request.question_ids))
        )

        result_id = cursor.fetchone()[0]

        connection.commit()

        return {
            "result_id": result_id,
            "exam_id": exam_id
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Start exam database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to start and record the exam."
        ) from exc

    finally:
        connection.close()


# COMPLETE EXAM
@router.post("/{result_id}/complete")
def complete_exam(result_id: int, request: CompleteExamRequest):

    if result_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid result ID.")

    question_ids = [answer.question_id for answer in request.answers]

    if len(set(question_ids)) != len(question_ids):
        raise HTTPException(
            status_code=400,
            detail="Each exam question may only be submitted once."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("SET TRANSACTION ISOLATION LEVEL SERIALIZABLE")

        cursor.execute(
            """
            SELECT "UserId", "ExamId", "Score", "TotalQuestions", "Status"
            FROM "Exam Results"
            WHERE "ResultId" = %s
            FOR UPDATE
            """,
            (result_id,)
        )

        result = cursor.fetchone()

        if result is None:
            raise HTTPException(status_code=404, detail="Exam result not found.")

        if result[0] != request.user_id:
            raise HTTPException(
                status_code=403,
                detail="This exam result belongs to another student."
            )

        if result[4] == "Completed":
            return {
                "result_id": result_id,
                "status": result[4],
                "message": "Exam result submitted and is awaiting release."
            }

        if result[4] != "InProgress":
            raise HTTPException(
                status_code=409,
                detail="This exam attempt cannot be completed."
            )

        if len(request.answers) != result[3]:
            raise HTTPException(
                status_code=400,
                detail="Submitted answers do not match the exam question count."
            )

        placeholders = ", ".join("%s" for _ in question_ids)

        cursor.execute(
            f"""
            SELECT
                questions."QuestionId",
                options."OptionId",
                options."IsCorrect"
            FROM "Exam Questions" AS exam_questions
            INNER JOIN "Questions" AS questions
                ON questions."QuestionId" = exam_questions."QuestionId"
            LEFT JOIN "Question Options" AS options
                ON options."QuestionId" = questions."QuestionId"
            WHERE exam_questions."ExamId" = %s
                AND questions."QuestionId" IN ({placeholders})
            """,
            (result[1], *question_ids)
        )

        valid_questions: set[int] = set()
        options_by_question: dict[int, dict[int, bool]] = {}

        for row in cursor.fetchall():
            question_id = row[0]
            option_id = row[1]
            is_correct = row[2]

            valid_questions.add(question_id)

            if option_id is not None:
                options_by_question.setdefault(question_id, {})[
                    option_id
                ] = bool(is_correct)

        if valid_questions != set(question_ids):
            raise HTTPException(
                status_code=400,
                detail="Submitted questions do not belong to this exam."
            )

        score = 0

        for answer in request.answers:
            question_options = options_by_question.get(
                answer.question_id, {}
            )

            if (
                answer.selected_option_id is not None
                and answer.selected_option_id not in question_options
            ):
                raise HTTPException(
                    status_code=400,
                    detail="A selected option does not belong to its question."
                )

            is_correct = bool(
                answer.selected_option_id is not None
                and question_options.get(answer.selected_option_id, False)
            )

            score += int(is_correct)

            cursor.execute(
                """
                INSERT INTO "Student Answers"
                    ("ResultId", "QuestionId", "SelectedOptionId",
                     "IsCorrect", "AnsweredAt")
                VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP)
                """,
                (
                    result_id,
                    answer.question_id,
                    answer.selected_option_id,
                    is_correct
                )
            )

        cursor.execute(
            """
            UPDATE "Exam Results"
            SET "Score" = %s,
                "CompletedAt" = CURRENT_TIMESTAMP,
                "DurationSeconds" = %s,
                "Status" = 'Completed'
            WHERE "ResultId" = %s AND "Status" = 'InProgress'
            """,
            (score, request.duration_seconds, result_id)
        )

        connection.commit()

        return {
            "result_id": result_id,
            "status": "Completed",
            "message": "Exam result submitted and is awaiting release."
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Complete exam database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to save the exam result."
        ) from exc

    finally:
        connection.close()


# GET STUDENT RESULT
@router.get("/{result_id}/student")
def get_student_result(result_id: int, user_id: int):

    if result_id <= 0 or user_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid result request.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                result."ResultId",
                result."UserId",
                result."Score",
                result."TotalQuestions",
                result."Status",
                result."Isreleased",
                exams."PassMark"
            FROM "Exam Results" AS result
            INNER JOIN "Exams" AS exams
                ON exams."ExamId" = result."ExamId"
            WHERE result."ResultId" = %s AND result."UserId" = %s
            """,
            (result_id, user_id)
        )

        result = cursor.fetchone()

        if result is None:
            raise HTTPException(status_code=404, detail="Exam result not found.")

        if result[4] != "Completed":
            return {
                "result_id": result[0],
                "status": result[4],
                "is_released": False
            }

        if not result[5]:
            return {
                "result_id": result[0],
                "status": result[4],
                "is_released": False,
                "message": "Your result is waiting for admin approval."
            }

        percentage = result[2] * 100 / result[3]

        return {
            "result_id": result[0],
            "status": result[4],
            "is_released": True,
            "score": result[2],
            "total_questions": result[3],
            "percentage": percentage,
            "pass_mark": float(result[6]),
            "passed": percentage >= float(result[6])
        }

    except HTTPException:
        raise

    except psycopg2.Error as exc:
        print("Get student result database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve the student result."
        ) from exc

    finally:
        connection.close()


# RELEASE OR HIDE STUDENT RESULT
@router.patch("/{result_id}/release")
def release_student_result(
    result_id: int,
    request: ResultReleaseUpdate
):

    if result_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid result ID.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT "Status"
            FROM "Exam Results"
            WHERE "ResultId" = %s
            """,
            (result_id,)
        )

        result = cursor.fetchone()

        if result is None:
            raise HTTPException(status_code=404, detail="Exam result not found.")

        if result[0] != "Completed":
            raise HTTPException(
                status_code=409,
                detail="Only completed exam results can be released."
            )

        cursor.execute(
            """
            UPDATE "Exam Results"
            SET "Isreleased" = %s
            WHERE "ResultId" = %s AND "Status" = 'Completed'
            """,
            (request.is_released, result_id)
        )

        connection.commit()

        return {
            "result_id": result_id,
            "is_released": request.is_released,
            "message": (
                "Result released to the student."
                if request.is_released
                else "Result hidden from the student."
            )
        }

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Release exam result database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to update result release status."
        ) from exc

    finally:
        connection.close()


# ABANDON EXAM
@router.post("/{result_id}/abandon")
def abandon_exam(result_id: int, request: AbandonExamRequest):

    if result_id <= 0:
        raise HTTPException(status_code=400, detail="Invalid result ID.")

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT "UserId", "Status"
            FROM "Exam Results"
            WHERE "ResultId" = %s
            FOR UPDATE
            """,
            (result_id,)
        )

        result = cursor.fetchone()

        if result is None:
            raise HTTPException(status_code=404, detail="Exam result not found.")

        if result[0] != request.user_id:
            raise HTTPException(
                status_code=403,
                detail="This exam result belongs to another student."
            )

        if result[1] == "Abandoned":
            return {"result_id": result_id, "status": "Abandoned"}

        if result[1] != "InProgress":
            raise HTTPException(
                status_code=409,
                detail="A completed exam cannot be abandoned."
            )

        cursor.execute(
            """
            UPDATE "Exam Results"
            SET "Status" = 'Abandoned',
                "CompletedAt" = CURRENT_TIMESTAMP,
                "DurationSeconds" = GREATEST(
                    0,
                    EXTRACT(
                        EPOCH FROM (
                            CURRENT_TIMESTAMP - "StartedAt"
                        )
                    )::integer
                )
            WHERE "ResultId" = %s AND "Status" = 'InProgress'
            """,
            (result_id,)
        )

        connection.commit()

        return {"result_id": result_id, "status": "Abandoned"}

    except HTTPException:
        connection.rollback()
        raise

    except psycopg2.Error as exc:
        connection.rollback()
        print("Abandon exam database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to close the exam attempt."
        ) from exc

    finally:
        connection.close()


# GET ALL EXAM RESULTS
@router.get("")
def get_exam_results():

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT
                result."ResultId",
                result."UserId",
                users."FullName",
                users."Email",
                result."ExamId",
                exams."ExamName",
                topics."TopicName",
                result."Score",
                result."TotalQuestions",
                exams."PassMark",
                result."StartedAt",
                result."CompletedAt",
                result."DurationSeconds",
                result."Status",
                result."Isreleased"
            FROM "Exam Results" AS result
            INNER JOIN "Users" AS users
                ON users."UserId" = result."UserId"
            LEFT JOIN "Exams" AS exams
                ON exams."ExamId" = result."ExamId"
            LEFT JOIN "Topics" AS topics
                ON topics."TopicId" = exams."TopicId"
            ORDER BY COALESCE(
                result."CompletedAt",
                result."StartedAt"
            ) DESC,
                result."ResultId" DESC
            """
        )

        results = []

        for row in cursor.fetchall():

            total_questions = row[8]

            percentage = (
                float(row[7] * 100 / total_questions)
                if total_questions
                else 0
            )

            results.append({
                "result_id": row[0],
                "user_id": row[1],
                "student_name": row[2],
                "student_email": row[3],
                "exam_id": row[4],
                "exam_name": row[5],
                "topic_name": row[6],
                "score": row[7],
                "total_questions": total_questions,
                "percentage": percentage,
                "pass_mark": (
                    float(row[9]) if row[9] is not None else None
                ),
                "started_at": (
                    row[10].isoformat() if row[10] else None
                ),
                "completed_at": (
                    row[11].isoformat() if row[11] else None
                ),
                "duration_seconds": row[12],
                "status": row[13],
                "is_released": bool(row[14])
            })

        return {"results": results}

    except psycopg2.Error as exc:
        print("Get exam results database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve exam results."
        ) from exc

    finally:
        connection.close()
