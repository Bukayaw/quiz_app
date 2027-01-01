
import psycopg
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
                SELECT DISTINCT ON (result."UserId")
                    result."UserId",
                    result."Score",
                    result."TotalQuestions",
                    exams."PassMark"
                FROM "Exam Results" AS result
                INNER JOIN "Exams" AS exams
                    ON exams."ExamId" = result."ExamId"
                WHERE result."Status" = 'Completed'
                ORDER BY
                    result."UserId",
                    result."CompletedAt" DESC NULLS LAST,
                    result."ResultId" DESC
            ),

            ResultStatistics AS (
                SELECT
                    COUNT(*) FILTER (
                        WHERE "Score" * 100.0 /
                        NULLIF("TotalQuestions", 0) >= "PassMark"
                    ) AS passed_students,

                    COUNT(*) FILTER (
                        WHERE "Score" * 100.0 /
                        NULLIF("TotalQuestions", 0) < "PassMark"
                    ) AS failed_students
                FROM LatestCompletedResults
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

                (SELECT passed_students FROM ResultStatistics)
                    AS passed_students,

                (SELECT failed_students FROM ResultStatistics)
                    AS failed_students,

                (
                    SELECT COUNT(*)
                    FROM "Users" AS users
                    WHERE COALESCE(
                        UPPER(BTRIM(users."Role")), ''
                    ) <> 'ADMIN'
                    AND NOT EXISTS (
                        SELECT 1
                        FROM "Exam Results" AS results
                        WHERE results."UserId" = users."UserId"
                    )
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

    except psycopg.Error as exc:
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
