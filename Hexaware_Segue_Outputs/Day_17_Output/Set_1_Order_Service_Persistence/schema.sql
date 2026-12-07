-- Set 1: Order Service Persistence Layer (SQL Server / T-SQL)
-- NOTE: SQL Server (sqlcmd) was not available in this environment, so this
-- script was verified by careful review only, not by live execution.
-- Run with: sqlcmd -S <server> -d OrderServiceDB -i schema.sql

IF DB_ID('OrderServiceDB') IS NULL
    CREATE DATABASE OrderServiceDB;
GO
USE OrderServiceDB;
GO

IF OBJECT_ID('dbo.Orders', 'U') IS NOT NULL DROP TABLE dbo.Orders;
IF OBJECT_ID('dbo.Products', 'U') IS NOT NULL DROP TABLE dbo.Products;
GO

CREATE TABLE dbo.Products (
    product_id   INT IDENTITY(1,1) PRIMARY KEY,
    sku          NVARCHAR(30)  NOT NULL UNIQUE,
    product_name NVARCHAR(100) NOT NULL,
    unit_price   DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    stock_qty    INT           NOT NULL CHECK (stock_qty >= 0)
);

CREATE TABLE dbo.Orders (
    order_id   INT IDENTITY(1,1) PRIMARY KEY,
    product_id INT NOT NULL REFERENCES dbo.Products(product_id),
    quantity   INT NOT NULL CHECK (quantity > 0),
    status     NVARCHAR(20) NOT NULL DEFAULT 'PLACED'
               CHECK (status IN ('PLACED','SHIPPED','CANCELLED')),
    total      DECIMAL(12,2) NOT NULL DEFAULT 0,
    created_at DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

INSERT INTO dbo.Products (sku, product_name, unit_price, stock_qty) VALUES
    ('SKU-1001', 'Wireless Mouse',  799.00, 100),
    ('SKU-1002', 'USB-C Hub',      2499.00,  50),
    ('SKU-1003', 'HDMI Cable 2m',   499.00, 200);
GO

-- Stored procedure: places an order atomically; rolls back on low stock.
IF OBJECT_ID('dbo.usp_PlaceOrder', 'P') IS NOT NULL DROP PROCEDURE dbo.usp_PlaceOrder;
GO
CREATE PROCEDURE dbo.usp_PlaceOrder
    @product_id INT,
    @quantity   INT,
    @order_id   INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @quantity <= 0
        BEGIN
            ROLLBACK TRANSACTION;
            THROW 50001, 'Quantity must be positive.', 1;
        END
        DECLARE @stock INT, @price DECIMAL(10,2);
        SELECT @stock = stock_qty, @price = unit_price
        FROM dbo.Products WITH (UPDLOCK, HOLDLOCK)
        WHERE product_id = @product_id;
        IF @stock IS NULL
        BEGIN
            ROLLBACK TRANSACTION;
            THROW 50002, 'Product not found.', 1;
        END
        IF @stock < @quantity
        BEGIN
            ROLLBACK TRANSACTION;   -- insufficient stock: nothing persists
            THROW 50003, 'Insufficient stock.', 1;
        END
        UPDATE dbo.Products SET stock_qty = stock_qty - @quantity
        WHERE product_id = @product_id;
        INSERT INTO dbo.Orders (product_id, quantity, status, total)
        VALUES (@product_id, @quantity, 'PLACED', @price * @quantity);
        SET @order_id = SCOPE_IDENTITY();
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO

-- Summary view consumed via fetchone / fetchmany / fetchall.
IF OBJECT_ID('dbo.vw_order_summary', 'V') IS NOT NULL DROP VIEW dbo.vw_order_summary;
GO
CREATE VIEW dbo.vw_order_summary AS
SELECT o.order_id, p.sku, p.product_name, o.quantity,
       o.total, o.status, o.created_at
FROM dbo.Orders o
JOIN dbo.Products p ON p.product_id = o.product_id;
GO
