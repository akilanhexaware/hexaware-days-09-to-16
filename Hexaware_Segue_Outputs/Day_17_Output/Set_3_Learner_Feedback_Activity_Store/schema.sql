-- Set 3: Learner Feedback and Activity Store - SQL side (SQL Server / T-SQL)
-- NOTE: SQL Server (sqlcmd) was not available in this environment, so this
-- script was verified by careful review only, not by live execution.
-- Run with: sqlcmd -S <server> -d LearningDB -i schema.sql

IF DB_ID('LearningDB') IS NULL
    CREATE DATABASE LearningDB;
GO
USE LearningDB;
GO

IF OBJECT_ID('dbo.Enrolments', 'U') IS NOT NULL DROP TABLE dbo.Enrolments;
IF OBJECT_ID('dbo.Learners', 'U') IS NOT NULL DROP TABLE dbo.Learners;
GO

CREATE TABLE dbo.Learners (
    learner_id INT IDENTITY(1,1) PRIMARY KEY,
    full_name  NVARCHAR(100) NOT NULL,
    email      NVARCHAR(150) NOT NULL UNIQUE
);

CREATE TABLE dbo.Enrolments (
    enrolment_id INT IDENTITY(1,1) PRIMARY KEY,
    learner_id   INT NOT NULL REFERENCES dbo.Learners(learner_id),
    course_code  NVARCHAR(20) NOT NULL,
    progress_pct INT NOT NULL CHECK (progress_pct BETWEEN 0 AND 100),
    CONSTRAINT UQ_learner_course UNIQUE (learner_id, course_code)
);

INSERT INTO dbo.Learners (full_name, email) VALUES
    ('Meera Nair', 'meera@example.com'),
    ('Arjun Rao',  'arjun@example.com'),
    ('Divya Shah', 'divya@example.com');
INSERT INTO dbo.Enrolments (learner_id, course_code, progress_pct) VALUES
    (1, 'PY-101', 80), (1, 'DB-201', 45),
    (2, 'PY-101', 100), (3, 'DB-201', 20);
GO

-- Progress view: read from LearnerDAO and joined with MongoDB feedback.
IF OBJECT_ID('dbo.vw_learner_progress', 'V') IS NOT NULL DROP VIEW dbo.vw_learner_progress;
GO
CREATE VIEW dbo.vw_learner_progress AS
SELECT l.learner_id, l.full_name, l.email, e.course_code, e.progress_pct
FROM dbo.Learners l
JOIN dbo.Enrolments e ON e.learner_id = l.learner_id;
GO
