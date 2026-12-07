/* ============================================================================
   Day 10 - Set 3 : Hospital Bed Capacity Control
   SQL Server 2025 (T-SQL)
   File : triggers.sql
   Covers: capacity-blocking trigger on admission (ward full => error) +
           AFTER INSERT/UPDATE/DELETE audit trigger into admission_audit.
   Run  : sqlcmd -S <server> -d master -i triggers.sql   (or run in SSMS)
   NOTE : sqlcmd was not available in this environment, so these scripts
          were verified by careful review only, not by live execution.
   ============================================================================ */

IF DB_ID(N'HospitalCapacity') IS NULL
    CREATE DATABASE HospitalCapacity;
GO

USE HospitalCapacity;
GO

/* ------------------------------ Schema ---------------------------------- */

IF OBJECT_ID(N'dbo.admission_audit', N'U') IS NOT NULL DROP TABLE dbo.admission_audit;
IF OBJECT_ID(N'dbo.admission', N'U') IS NOT NULL DROP TABLE dbo.admission;
IF OBJECT_ID(N'dbo.ward', N'U') IS NOT NULL DROP TABLE dbo.ward;
GO

CREATE TABLE dbo.ward (
    ward_id       INT            NOT NULL PRIMARY KEY,
    ward_name     NVARCHAR(100) NOT NULL,
    capacity      INT            NOT NULL CHECK (capacity > 0),
    occupied_beds INT            NOT NULL DEFAULT (0) CHECK (occupied_beds >= 0)
);
GO

CREATE TABLE dbo.admission (
    admission_id INT           IDENTITY(1,1) NOT NULL PRIMARY KEY,
    ward_id      INT           NOT NULL REFERENCES dbo.ward (ward_id),
    patient_name NVARCHAR(100) NOT NULL,
    admitted_at  DATETIME2     NOT NULL DEFAULT (SYSDATETIME()),
    discharged_at DATETIME2    NULL
);
GO

-- History of every admission change; never updated/deleted by design.
CREATE TABLE dbo.admission_audit (
    audit_id     BIGINT        IDENTITY(1,1) NOT NULL PRIMARY KEY,
    action       CHAR(6)       NOT NULL CHECK (action IN (N'INSERT', N'UPDATE', N'DELETE')),
    admission_id INT           NOT NULL,
    ward_id      INT           NOT NULL,
    patient_name NVARCHAR(100) NOT NULL,
    changed_by   SYSNAME       NOT NULL DEFAULT (SUSER_SNAME()),
    changed_at   DATETIME2     NOT NULL DEFAULT (SYSDATETIME())
);
GO

DENY UPDATE, DELETE ON dbo.admission_audit TO PUBLIC;
GO

/* Sample wards: ward 1 (General) is ALREADY FULL (4/4); ward 2 has space. */
INSERT INTO dbo.ward (ward_id, ward_name, capacity, occupied_beds) VALUES
    (1, N'General Ward',  4, 4),
    (2, N'Cardiac Ward',  6, 2),
    (3, N'Paediatric Ward', 5, 0);
GO

/* ---- Trigger 1 : block admissions when the ward is full (Task 1) --------- */
/* INSTEAD OF INSERT so the capacity check happens BEFORE any row is stored.
   Set-based: counts requested beds per ward across the whole inserted set,
   so a multi-row insert that overflows capacity is rejected as one unit.
   Raises a meaningful per-ward error with THROW; nothing is inserted. */

IF OBJECT_ID(N'dbo.trg_admission_capacity_guard', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_admission_capacity_guard;
GO

CREATE TRIGGER dbo.trg_admission_capacity_guard
ON dbo.admission
INSTEAD OF INSERT
AS
BEGIN
    SET NOCOUNT ON;

    -- Find every ward where the batch would overflow capacity.
    DECLARE @overflow NVARCHAR(MAX);

    SELECT @overflow = STRING_AGG(
               CONCAT(N'Ward ', w.ward_id, N' (', w.ward_name, N'): capacity ',
                      w.capacity, N', occupied ', w.occupied_beds,
                      N', requested ', r.requested),
               N'; ')
    FROM dbo.ward AS w
    INNER JOIN (SELECT ward_id, COUNT(*) AS requested
                FROM inserted
                GROUP BY ward_id) AS r
        ON r.ward_id = w.ward_id
    WHERE w.occupied_beds + r.requested > w.capacity;

    IF (@overflow IS NOT NULL)
    BEGIN
        ;THROW 50003,
              CONCAT(N'Admission rejected - ward at full capacity. ', @overflow,
                     N'. No rows from this statement were admitted.'),
              1;
    END

    -- Capacity is fine: store every row and bump occupancy per ward.
    INSERT INTO dbo.admission (ward_id, patient_name, admitted_at, discharged_at)
    SELECT ward_id, patient_name, admitted_at, discharged_at
    FROM inserted;

    UPDATE w
    SET w.occupied_beds = w.occupied_beds + r.requested
    FROM dbo.ward AS w
    INNER JOIN (SELECT ward_id, COUNT(*) AS requested
                FROM inserted
                GROUP BY ward_id) AS r
        ON r.ward_id = w.ward_id;
END;
GO

/* -------- Trigger 2 : AFTER audit of all admission changes (Task 2) ------- */
/* Fires for the INSERT the guard performs above, plus any direct UPDATE or
   DELETE on admission (e.g. discharge updates, record corrections). */

IF OBJECT_ID(N'dbo.trg_admission_audit', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_admission_audit;
GO

CREATE TRIGGER dbo.trg_admission_audit
ON dbo.admission
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO dbo.admission_audit (action, admission_id, ward_id, patient_name)
    SELECT CASE WHEN d.admission_id IS NULL THEN N'INSERT' ELSE N'UPDATE' END,
           i.admission_id, i.ward_id, i.patient_name
    FROM inserted AS i
    LEFT JOIN deleted AS d ON d.admission_id = i.admission_id;

    INSERT INTO dbo.admission_audit (action, admission_id, ward_id, patient_name)
    SELECT N'DELETE', d.admission_id, d.ward_id, d.patient_name
    FROM deleted AS d
    LEFT JOIN inserted AS i ON i.admission_id = d.admission_id
    WHERE i.admission_id IS NULL;
END;
GO
