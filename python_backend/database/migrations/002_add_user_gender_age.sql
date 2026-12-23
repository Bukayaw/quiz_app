IF COL_LENGTH('dbo.Users', 'Gender') IS NULL
BEGIN
    ALTER TABLE dbo.Users
    ADD Gender NVARCHAR(50) NULL;
END;

IF COL_LENGTH('dbo.Users', 'Age') IS NULL
BEGIN
    ALTER TABLE dbo.Users
    ADD Age INT NULL;
END;

IF NOT EXISTS (
    SELECT 1
    FROM sys.check_constraints
    WHERE name = 'CK_Users_Age'
        AND parent_object_id = OBJECT_ID('dbo.Users')
)
BEGIN
    ALTER TABLE dbo.Users
    ADD CONSTRAINT CK_Users_Age CHECK (Age BETWEEN 1 AND 120);
END;
