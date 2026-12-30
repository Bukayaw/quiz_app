
import psycopg2
from fastapi import APIRouter, HTTPException

from database import get_connection

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/stats")
def get_dashboard_stats():
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            WITH LatestCompletedResults AS (
                SELECT
                    result."UserId",
                    result."Score",
                    result."TotalQuestions",
                    exams."PassMark",
                    ROW_NUMBER() OVER (
                        PARTITION BY result."UserId"
                        ORDER BY
                            result."CompletedAt" DESC NULLS LAST,
                            result."ResultId" DESC
                    ) AS attempt_rank
                FROM "Exam Results" AS result
                INNER JOIN "Exams" AS exams
                    ON exams."ExamId" = result."ExamId"
                WHERE result."Status" = 'Completed'
            ),
            StudentsWithAttempts AS (
                SELECT DISTINCT "UserId"
                FROM "Exam Results"
            )
            SELECT
                (
                    SELECT COUNT(*)
                    FROM "Users"
                    WHERE COALESCE(UPPER(BTRIM("Role")), '') <> 'ADMIN'
                ) AS registered_users,

                (
                    SELECT COUNT(DISTINCT "UserId")
                    FROM "Exam Results"
                ) AS exam_takers,

                (
                    SELECT COUNT(*)
                    FROM "Exam Results"
                ) AS exam_attempts,

                (
                    SELECT COUNT(*)
                    FROM "Questions"
                    WHERE "IsActive" = TRUE
                ) AS total_questions,

                (
                    SELECT COUNT(*)
                    FROM "Topics"
                    WHERE "IsActive" = TRUE
                    AND "IsDeleted" = FALSE
                ) AS total_topics,

                (
                    SELECT COUNT(*)
                    FROM "Exams"
                    WHERE "IsActive" = TRUE
                ) AS total_exams,

                (
                    SELECT COUNT(*)
                    FROM LatestCompletedResults
                    WHERE attempt_rank = 1
                      AND "Score" * 100.0 /
                        NULLIF("TotalQuestions", 0) >= "PassMark"
                ) AS passed_students,

                (
                    SELECT COUNT(*)
                    FROM LatestCompletedResults
                    WHERE attempt_rank = 1
                      AND "Score" * 100.0 /
                        NULLIF("TotalQuestions", 0) < "PassMark"
                ) AS failed_students,

                (
                    SELECT COUNT(*)
                    FROM "Users" AS users
                    LEFT JOIN StudentsWithAttempts AS attempts
                        ON attempts."UserId" = users."UserId"
                    WHERE COALESCE(UPPER(BTRIM(users."Role")), '') <> 'ADMIN'
                    AND attempts."UserId" IS NULL
                ) AS students_not_taken_exam
        """)

        row = cursor.fetchone()

        if row is None:
            raise HTTPException(
                status_code=500,
                detail="Dashboard statistics were not returned."
            )

        return {
            "registered_users": row[0],
            "exam_takers": row[1],
            "exam_attempts": row[2],
            "total_questions": row[3],
            "total_topics": row[4],
            "total_exams": row[5],
            "passed_students": row[6],
            "failed_students": row[7],
            "students_not_taken_exam": row[8]
        }

    except HTTPException:
        raise

    except psycopg2.Error as exc:
        print("DASHBOARD DATABASE ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve dashboard statistics."
        ) from exc

    except Exception as exc:
        print("DASHBOARD ERROR:", repr(exc))
        raise HTTPException(
            status_code=500,
            detail="An unexpected dashboard error occurred."
        ) from exc

    finally:
        if cursor is not None:
            cursor.close()

        if connection is not None:
            connection.close()
