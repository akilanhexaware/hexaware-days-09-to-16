-- =====================================================================
-- Day 09 | Set 1 Retail Order Fulfilment : PROCEDURE + FUNCTIONS (T-SQL)
-- Task 2: usp_PlaceOrder (params + OUTPUT order no, TRY...CATCH txn).
-- Task 3: fn_OrderTotalWithTax (scalar) + inline TVF of a customer's orders.
-- =====================================================================
USE RetailFulfilment;
GO

-- ---------------------------------------------------------------- Task 2
IF OBJECT_ID(N'dbo.usp_PlaceOrder', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_PlaceOrder;
GO
CREATE PROCEDURE dbo.usp_PlaceOrder
    @CustomerID INT,
    @ProductID  INT,
    @Qty        INT,
    @OrderNo    INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @OrderNo = NULL;

    -- Input validation BEFORE opening the transaction (fast fail).
    IF @Qty IS NULL OR @Qty <= 0
        THROW 50001, N'Quantity must be a positive integer.', 1;
    IF NOT EXISTS (SELECT 1 FROM dbo.Customers WHERE CustomerID = @CustomerID)
        THROW 50002, N'Customer does not exist.', 1;

    DECLARE @Price DECIMAL(10,2), @Stock INT;
    SELECT @Price = UnitPrice, @Stock = StockQty
    FROM   dbo.Products WITH (UPDLOCK, HOLDLOCK)
    WHERE  ProductID = @ProductID AND IsActive = 1;

    IF @Price IS NULL
        THROW 50003, N'Product does not exist or is inactive.', 1;
    IF @Stock < @Qty
        THROW 50004, N'Insufficient stock for this order.', 1;

    BEGIN TRY
        BEGIN TRANSACTION;

        INSERT INTO dbo.Orders (CustomerID, Status)
        VALUES (@CustomerID, N'Pending');
        SET @OrderNo = SCOPE_IDENTITY();

        INSERT INTO dbo.OrderLines (OrderNo, ProductID, Qty, UnitPrice)
        VALUES (@OrderNo, @ProductID, @Qty, @Price);

        UPDATE dbo.Products SET StockQty = StockQty - @Qty
        WHERE  ProductID = @ProductID;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        SET @OrderNo = NULL;
        THROW;  -- re-throw original error to the caller
    END CATCH;
END;
GO

-- Demo:
-- DECLARE @NewOrder INT;
-- EXEC dbo.usp_PlaceOrder @CustomerID = 1, @ProductID = 3, @Qty = 2, @OrderNo = @NewOrder OUTPUT;
-- SELECT @NewOrder AS NewOrderNo;

-- ---------------------------------------------------------------- Task 3
-- Scalar function: order total including 18% GST.
IF OBJECT_ID(N'dbo.fn_OrderTotalWithTax', N'FN') IS NOT NULL DROP FUNCTION dbo.fn_OrderTotalWithTax;
GO
CREATE FUNCTION dbo.fn_OrderTotalWithTax (@OrderNo INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @Net DECIMAL(12,2);
    SELECT @Net = SUM(Qty * UnitPrice)
    FROM   dbo.OrderLines
    WHERE  OrderNo = @OrderNo;
    RETURN ROUND(ISNULL(@Net, 0) * 1.18, 2);
END;
GO

-- Inline table-valued function: all orders of one customer (with tax column).
IF OBJECT_ID(N'dbo.tvf_CustomerOrders', N'IF') IS NOT NULL DROP FUNCTION dbo.tvf_CustomerOrders;
GO
CREATE FUNCTION dbo.tvf_CustomerOrders (@CustomerID INT)
RETURNS TABLE
AS
RETURN (
    SELECT o.OrderNo, o.OrderDate, o.Status,
           SUM(l.Qty * l.UnitPrice)        AS NetTotal,
           dbo.fn_OrderTotalWithTax(o.OrderNo) AS TotalWithTax
    FROM   dbo.Orders AS o
    JOIN   dbo.OrderLines AS l ON l.OrderNo = o.OrderNo
    WHERE  o.CustomerID = @CustomerID
    GROUP  BY o.OrderNo, o.OrderDate, o.Status
);
GO

-- Demo:
-- SELECT dbo.fn_OrderTotalWithTax(1001) AS Order1001WithTax;
-- SELECT * FROM dbo.tvf_CustomerOrders(1);

-- ---- Procedure vs Functions (comparison, also in comparison_note.txt) ----
-- usp_PlaceOrder (procedure): performs ACTIONS (INSERT/UPDATE in a transaction),
--   takes IN + OUTPUT params, called with EXEC, cannot be used inside SELECT.
-- fn_OrderTotalWithTax (scalar): computes ONE value, usable inline in SELECT/WHERE,
--   must be deterministic-ish; calling it row-by-row can hurt performance.
-- tvf_CustomerOrders (inline TVF): returns a TABLE, usable in FROM/JOIN like a
--   parameterised view; inline TVFs optimise far better than scalar functions.
GO
