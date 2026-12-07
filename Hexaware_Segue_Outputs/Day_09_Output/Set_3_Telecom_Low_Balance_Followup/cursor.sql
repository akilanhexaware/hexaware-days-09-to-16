-- =====================================================================
-- Day 09 | Set 3 Telecom Low-Balance Follow-up : CURSOR vs SET-BASED
-- Task 4: cursor inserts one notification per subscriber below 50 units;
-- then the same job as one INSERT...SELECT; timing comparison included.
-- =====================================================================
USE TelecomPrepaid;
GO

-- ---------------------------------------------------------------- Cursor version
IF OBJECT_ID(N'dbo.usp_NotifyLowBalance_Cursor', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_NotifyLowBalance_Cursor;
GO
CREATE PROCEDURE dbo.usp_NotifyLowBalance_Cursor
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @SubID INT, @Bal DECIMAL(10,2);

    DECLARE lowbal_cur CURSOR LOCAL FAST_FORWARD FOR
        SELECT SubscriberID, Balance
        FROM   dbo.Subscribers
        WHERE  SubType = N'Prepaid' AND Balance < 50
        ORDER  BY SubscriberID;

    OPEN lowbal_cur;
    FETCH NEXT FROM lowbal_cur INTO @SubID, @Bal;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        INSERT INTO dbo.Notifications (SubscriberID, Message)
        VALUES (@SubID, N'Low balance alert: current balance '
                        + CAST(@Bal AS NVARCHAR(20))
                        + N' units. Please recharge soon.');
        FETCH NEXT FROM lowbal_cur INTO @SubID, @Bal;
    END;

    CLOSE lowbal_cur;
    DEALLOCATE lowbal_cur;
END;
GO

-- ---------------------------------------------------------------- Set-based version
IF OBJECT_ID(N'dbo.usp_NotifyLowBalance_SetBased', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_NotifyLowBalance_SetBased;
GO
CREATE PROCEDURE dbo.usp_NotifyLowBalance_SetBased
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO dbo.Notifications (SubscriberID, Message)
    SELECT SubscriberID,
           N'Low balance alert: current balance '
           + CAST(Balance AS NVARCHAR(20))
           + N' units. Please recharge soon.'
    FROM   dbo.Subscribers
    WHERE  SubType = N'Prepaid' AND Balance < 50;
END;
GO

-- ---------------------------------------------------------------- Timing comparison
-- Run once each (after clearing test rows) and compare elapsed_ms:
-- DELETE FROM dbo.Notifications;
-- SET STATISTICS TIME ON;
-- EXEC dbo.usp_NotifyLowBalance_Cursor;    -- row-by-row: N singleton INSERTs
-- DELETE FROM dbo.Notifications;
-- EXEC dbo.usp_NotifyLowBalance_SetBased;  -- one INSERT...SELECT
-- SET STATISTICS TIME OFF;
-- Expected: near-identical on 2 demo rows, but the set-based plan wins
-- decisively at scale (one scan + one bulk insert vs N round-trips).
GO
