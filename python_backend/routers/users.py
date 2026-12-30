import psycopg
from fastapi import APIRouter, HTTPException, Path
import bcrypt

from database.connection import get_connection
from schemas.user import LoginUser, RegisterUser, UpdateUser

router = APIRouter(prefix="/users", tags=["Users"])


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


@router.post("/register", status_code=201)
def register(user: RegisterUser):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT "UserId"
            FROM "Users"
            WHERE LOWER(TRIM("Email")) = %s OR TRIM("Phone") = %s
            """,
            (user.email, user.phone),
        )
        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="This email or phone number is already registered.",
            )

        cursor.execute(
            """
            INSERT INTO "Users"
                ("FullName", "Gender", "Age", "Region", "Address", "Role",
                "Phone", "Email", "password")
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING "UserId", "CreatedAt"
            """,
            (
                user.full_name,
                user.gender,
                user.age,
                user.region,
                user.address,
                "User",
                user.phone,
                user.email,
                hash_password(user.password),
            ),
        )
        user_id, created_at = cursor.fetchone()
        connection.commit()

        return {
            "message": "Registration successful",
            "user_id": user_id,
            "full_name": user.full_name,
            "gender": user.gender,
            "age": user.age,
            "region": user.region,
            "address": user.address,
            "role": "User",
            "phone": user.phone,
            "email": user.email,
            "created_at": created_at.isoformat() if created_at else None,
        }
    except HTTPException:
        connection.rollback()
        raise
    except psycopg.Error as exc:
        connection.rollback()
        print("Registration database error:", exc)
        if exc.sqlstate == "23505":
            raise HTTPException(
                status_code=409,
                detail="This email or phone number is already registered.",
            ) from exc
        raise HTTPException(
            status_code=500,
            detail="Database error while saving the user.",
        ) from exc
    finally:
        connection.close()


@router.post("/login")
def login(user: LoginUser):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT "UserId", "FullName", "Gender", "Age", "Email",
            "password", "Role"
            FROM "Users"
            WHERE LOWER(TRIM("Email")) = %s
            """,
            (str(user.email).strip().lower(),),
        )
        result = cursor.fetchone()

        if result is None:
            raise HTTPException(
                status_code=404,
                detail="This email is not registered. Please sign up first.",
            )

        if not verify_password(user.password, result[5]):
            raise HTTPException(status_code=401, detail="Incorrect password.")

        return {
            "message": "Login successful",
            "user_id": result[0],
            "full_name": result[1],
            "gender": result[2],
            "age": result[3],
            "email": result[4],
            "role": result[6],
        }
    except HTTPException:
        raise
    except psycopg.Error as exc:
        print("Login database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Login failed because of a database error.",
        ) from exc
    finally:
        connection.close()


@router.get("")
def get_users():
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT "UserId", "FullName", "Gender", "Age", "Region",
            "Address", "Role", "Phone", "Email"
            FROM "Users"
            ORDER BY "UserId" DESC
            """
        )
        rows = cursor.fetchall()

        return {
            "users": [
                {
                    "user_id": row[0],
                    "full_name": row[1],
                    "gender": row[2],
                    "age": row[3],
                    "region": row[4],
                    "address": row[5],
                    "role": row[6],
                    "phone": row[7],
                    "email": row[8],
                }
                for row in rows
            ]
        }
    except psycopg.Error as exc:
        print("Get users database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve users.",
        ) from exc
    finally:
        connection.close()


@router.put("/{user_id}")
def update_user(user: UpdateUser, user_id: int = Path(gt=0)):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute(
            'SELECT "UserId" FROM "Users" WHERE "UserId" = %s',
            (user_id,),
        )
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail="User not found.")

        cursor.execute(
            """
            SELECT "UserId"
            FROM "Users"
            WHERE (LOWER(TRIM("Email")) = %s OR TRIM("Phone") = %s)
                AND "UserId" <> %s
            """,
            (str(user.email).strip().lower(), user.phone.strip(), user_id),
        )
        if cursor.fetchone() is not None:
            raise HTTPException(
                status_code=409,
                detail="This email or phone number is already in use.",
            )

        cursor.execute(
            """
            UPDATE "Users"
            SET "FullName" = %s, "Gender" = %s, "Age" = %s, "Region" = %s,
                "Address" = %s, "Role" = %s, "Phone" = %s, "Email" = %s
            WHERE "UserId" = %s
            """,
            (
                user.full_name.strip(),
                user.gender,
                user.age,
                user.region.strip(),
                user.address.strip(),
                user.role.strip(),
                user.phone.strip(),
                str(user.email).strip().lower(),
                user_id,
            ),
        )
        connection.commit()
        return {"message": "User updated successfully"}
    except HTTPException:
        connection.rollback()
        raise
    except psycopg.Error as exc:
        connection.rollback()
        print("Update user database error:", exc)
        raise HTTPException(
            status_code=500,
            detail="Failed to update the user.",
        ) from exc
    finally:
        connection.close()


@router.delete("/{user_id}")
def delete_user(user_id: int = Path(gt=0)):
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute('DELETE FROM "Users" WHERE "UserId" = %s', (user_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="User not found.")

        connection.commit()
        return {"message": "User deleted successfully"}
    except HTTPException:
        connection.rollback()
        raise
    except psycopg.Error as exc:
        connection.rollback()
        print("Delete user database error:", exc)
        if exc.sqlstate == "23503":
            raise HTTPException(
                status_code=409,
                detail=(
                    "This user cannot be deleted because related records "
                    "exist."
                ),
            ) from exc
        raise HTTPException(
            status_code=500,
            detail="Failed to delete the user.",
        ) from exc
    finally:
        connection.close()
