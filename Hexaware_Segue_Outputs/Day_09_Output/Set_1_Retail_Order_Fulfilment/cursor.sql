-- =====================================================================
-- Day 09 | Set 1 Retail Order Fulfilment : CURSOR vs SET-BASED (T-SQL)
-- Task 4: cursor walks orders Pending for > 3 days and inserts a follow-up
-- row per order; then the SAME job as one set-based statement.
-- =====================================================================
USE RetailFulfilment;
GO

-- ---------------------------------------------------------------- Cursor version
IF OBJECT_ID(N'dbo.usp_FlagStaleOrders_Cursor', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_FlagStaleOrders_Cursor;
GO
CREATE PROCEDURE dbo.usp_FlagStaleOrders_Cursor
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @OrderNo INT, @DaysPending INT;

    -- LOCAL FAST_FORWARD = read-only, forward-only: cheapest cursor type.
    DECLARE stale_cur CURSOR LOCAL FAST_FORWARD FOR
        SELECT OrderNo, DATEDIFF(DAY, OrderDate, SYSDATETIME())
        FROM   dbo.Orders
        WHERE  Status = N'Pending'
          AND  OrderDate < DATEADD(DAY, -3, SYSDATETIME())
        ORDER  BY OrderNo;

    OPEN stale_cur;
    FETCH NEXT FROM stale_cur INTO @OrderNo, @DaysPending;

    WHILE @@FETCH_STATUS = 0
    BEGIN
        IF NOT EXISTS (SELECT 1 FROM dbo.FollowUp
                       WHERE OrderNo = @OrderNo
                         AND Reason LIKE N'Stale pending%')
        BEGIN
            INSERT INTO dbo.FollowUp (OrderNo, Reason)
            VALUES (@OrderNo,
                    N'Stale pending: open for ' + CAST(@DaysPending AS NVARCHAR(10)) + N' days; please expedite.');
        END;
        FETCH NEXT FROM stale_cur INTO @OrderNo, @DaysPending;
    END;

    CLOSE stale_cur;
    DEALLOCATE stale_cur;
END;
GO

-- ---------------------------------------------------------------- Set-based version
IF OBJECT_ID(N'dbo.usp_FlagStaleOrders_SetBased', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_FlagStaleOrders_SetBased;
GO
CREATE PROCEDURE dbo.usp_FlagStaleOrders_SetBased
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO dbo.FollowUp (OrderNo, Reason)
    SELECT o.OrderNo,
           N'Stale pending: open for ' + CAST(DATEDIFF(DAY, o.OrderDate, SYSDATETIME()) AS NVARCHAR(10))
           + N' days; please expedite.'
    FROM   dbo.Orders AS o
    WHERE  o.Status = N'Pending'
      AND  o.OrderDate < DATEADD(DAY, -3, SYSDATETIME())
      AND  NOT EXISTS (SELECT 1 FROM dbo.FollowUp AS f
                       WHERE f.OrderNo = o.OrderNo
                         AND f.Reason LIKE N'Stale pending%');
END;
GO

-- Demo (both are idempotent thanks to the NOT EXISTS guard):
-- EXEC dbo.usp_FlagStaleOrders_Cursor;
-- EXEC dbo.usp_FlagStaleOrders_SetBased;
-- SELECT * FROM dbo.FollowUp ORDER BY FollowUpID;
GO
