-- =====================================================================
-- Day 09 | Set 1 Retail Order Fulfilment : VIEWS (SQL Server 2025 / T-SQL)
-- Task 1: vw_order_summary (hides cost price + supplier),
--         vw_low_stock, and an updatable view WITH CHECK OPTION.
-- =====================================================================
USE RetailFulfilment;
GO

-- 1a. Order summary: exposes selling info only.
--     CostPrice and SupplierID are deliberately NOT selected.
IF OBJECT_ID(N'dbo.vw_order_summary', N'V') IS NOT NULL DROP VIEW dbo.vw_order_summary;
GO
CREATE VIEW dbo.vw_order_summary
AS
SELECT o.OrderNo,
       c.CustomerName,
       c.City,
       o.OrderDate,
       o.Status,
       SUM(l.Qty * l.UnitPrice) AS OrderTotal
FROM   dbo.Orders     AS o
JOIN   dbo.Customers  AS c ON c.CustomerID = o.CustomerID
JOIN   dbo.OrderLines AS l ON l.OrderNo = o.OrderNo
GROUP  BY o.OrderNo, c.CustomerName, c.City, o.OrderDate, o.Status;
GO

-- 1b. Low-stock alert view.
IF OBJECT_ID(N'dbo.vw_low_stock', N'V') IS NOT NULL DROP VIEW dbo.vw_low_stock;
GO
CREATE VIEW dbo.vw_low_stock
AS
SELECT ProductID, ProductName, StockQty, ReorderLevel
FROM   dbo.Products
WHERE  IsActive = 1
  AND  StockQty <= ReorderLevel;
GO

-- 1c. Updatable view WITH CHECK OPTION: only active products are visible,
--     and no INSERT/UPDATE through the view may create an inactive row.
IF OBJECT_ID(N'dbo.vw_active_products', N'V') IS NOT NULL DROP VIEW dbo.vw_active_products;
GO
CREATE VIEW dbo.vw_active_products
AS
SELECT ProductID, ProductName, UnitPrice, StockQty, IsActive
FROM   dbo.Products
WHERE  IsActive = 1
WITH CHECK OPTION;
GO

-- ---- Demonstration ----
-- Reads (allowed to every application through one consistent rule):
SELECT * FROM dbo.vw_order_summary ORDER BY OrderNo;
SELECT * FROM dbo.vw_low_stock ORDER BY ProductID;

-- Updatable-view demo: price change through the view succeeds ...
UPDATE dbo.vw_active_products SET UnitPrice = 92.00 WHERE ProductID = 3;

-- ... but deactivating a row through the view FAILS (CHECK OPTION blocks it,
-- because the row would disappear from the view):
-- UPDATE dbo.vw_active_products SET IsActive = 0 WHERE ProductID = 3;  -- error 550
GO
