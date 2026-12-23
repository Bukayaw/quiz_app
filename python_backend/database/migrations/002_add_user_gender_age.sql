ALTER TABLE "Users"
    ADD COLUMN IF NOT EXISTS "Gender" VARCHAR(50),
    ADD COLUMN IF NOT EXISTS "Age" INTEGER;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_constraint
        WHERE conname = 'ck_users_age'
            AND conrelid = '"Users"'::regclass
    ) THEN
        ALTER TABLE "Users"
            ADD CONSTRAINT ck_users_age CHECK ("Age" BETWEEN 1 AND 120);
    END IF;
END
$$;
