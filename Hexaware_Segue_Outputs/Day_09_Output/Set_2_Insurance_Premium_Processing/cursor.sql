-- =====================================================================
-- Day 09 | Set 2 Insurance Premium Processing : CURSOR vs SET-BASED
-- Task 4: cursor loops over policies with lapsed (overdue) premium, sets
-- status to 'Lapsed' and logs each update; then the set-based rewrite.
-- "Lapsed premium" = Active policy whose DueDate is already past.
-- =====================================================================
USE InsuranceRenewals;
GO

-- ---------------------------------------------------------------- Cursor version
IF OBJECT_ID(N'dbo.usp_MarkLapsed_Cursor', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_MarkLapsed_Cursor;
GO
CREATE PROCEDURE dbo.usp_MarkLapsed_Cursor
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @PolicyID INT;

    DECLARE lapse_cur CURSOR LOCAL FAST_FORWARD FOR
        SELECT PolicyID
        FROM   dbo.Policies
        WHERE  Status = N'Active'
          AND  DueDate < CAST(GETDATE() AS DATE)
        ORDER  BY PolicyID;

    OPEN lapse_cur;
    FETCH NEXT FROM lapse_cur INTO @PolicyID;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        UPDATE dbo.Policies SET Status = N'Lapsed'
        WHERE  PolicyID = @PolicyID AND Status = N'Active';

        IF @@ROWCOUNT > 0
            INSERT INTO dbo.LapsedLog (PolicyID, Note)
            VALUES (@PolicyID, N'Marked Lapsed by cursor job (premium overdue).');

        FETCH NEXT FROM lapse_cur INTO @PolicyID;
    END;

    CLOSE lapse_cur;
    DEALLOCATE lapse_cur;
END;
GO

-- ---------------------------------------------------------------- Set-based version
IF OBJECT_ID(N'dbo.usp_MarkLapsed_SetBased', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_MarkLapsed_SetBased;
GO
CREATE PROCEDURE dbo.usp_MarkLapsed_SetBased
AS
BEGIN
    SET NOCOUNT ON;

    -- One UPDATE for all rows ...
    UPDATE dbo.Policies
    SET    Status = N'Lapsed'
    OUTPUT inserted.PolicyID,
           N'Marked Lapsed by set-based job (premium overdue).',
           SYSDATETIME()
    INTO   dbo.LapsedLog (PolicyID, Note, LoggedAt)
    WHERE  Status = N'Active'
      AND  DueDate < CAST(GETDATE() AS DATE);
END;
GO

-- Demo (both idempotent: only Active rows qualify, so re-runs touch nothing):
-- EXEC dbo.usp_MarkLapsed_Cursor;
-- EXEC dbo.usp_MarkLapsed_SetBased;
-- SELECT PolicyID, Status FROM dbo.Policies ORDER BY PolicyID;
-- SELECT * FROM dbo.LapsedLog ORDER BY LogID;
GO
