-- =====================================================================
-- Day 09 | Set 1 Retail Order Fulfilment : SCHEMA (SQL Server 2025 / T-SQL)
-- =====================================================================
-- Run this file first. It creates a self-contained demo database.
-- =====================================================================

IF DB_ID(N'RetailFulfilment') IS NULL
    CREATE DATABASE RetailFulfilment;
GO
USE RetailFulfilment;
GO

-- Clean re-run support
IF OBJECT_ID(N'dbo.FollowUp', N'U') IS NOT NULL DROP TABLE dbo.FollowUp;
IF OBJECT_ID(N'dbo.OrderLines', N'U') IS NOT NULL DROP TABLE dbo.OrderLines;
IF OBJECT_ID(N'dbo.Orders', N'U') IS NOT NULL DROP TABLE dbo.Orders;
IF OBJECT_ID(N'dbo.Products', N'U') IS NOT NULL DROP TABLE dbo.Products;
IF OBJECT_ID(N'dbo.Customers', N'U') IS NOT NULL DROP TABLE dbo.Customers;
IF OBJECT_ID(N'dbo.Suppliers', N'U') IS NOT NULL DROP TABLE dbo.Suppliers;
GO

CREATE TABLE dbo.Suppliers (
    SupplierID   INT IDENTITY(1,1) PRIMARY KEY,
    SupplierName NVARCHAR(100) NOT NULL,
    ContactEmail NVARCHAR(100) NULL
);

CREATE TABLE dbo.Customers (
    CustomerID   INT IDENTITY(1,1) PRIMARY KEY,
    CustomerName NVARCHAR(100) NOT NULL,
    Email        NVARCHAR(100) NOT NULL,
    City         NVARCHAR(60)  NULL
);

CREATE TABLE dbo.Products (
    ProductID    INT IDENTITY(1,1) PRIMARY KEY,
    ProductName  NVARCHAR(100) NOT NULL,
    SupplierID   INT NOT NULL REFERENCES dbo.Suppliers(SupplierID),
    UnitPrice    DECIMAL(10,2) NOT NULL CHECK (UnitPrice >= 0),
    CostPrice    DECIMAL(10,2) NOT NULL CHECK (CostPrice >= 0),  -- sensitive: hidden by views
    StockQty     INT NOT NULL DEFAULT 0 CHECK (StockQty >= 0),
    ReorderLevel INT NOT NULL DEFAULT 10,
    IsActive     BIT NOT NULL DEFAULT 1
);

CREATE TABLE dbo.Orders (
    OrderNo     INT IDENTITY(1001,1) PRIMARY KEY,
    CustomerID  INT NOT NULL REFERENCES dbo.Customers(CustomerID),
    OrderDate   DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    Status      NVARCHAR(20) NOT NULL DEFAULT N'Pending'
                CHECK (Status IN (N'Pending', N'Packed', N'Shipped', N'Delivered', N'Cancelled'))
);

CREATE TABLE dbo.OrderLines (
    OrderNo   INT NOT NULL REFERENCES dbo.Orders(OrderNo),
    ProductID INT NOT NULL REFERENCES dbo.Products(ProductID),
    Qty       INT NOT NULL CHECK (Qty > 0),
    UnitPrice DECIMAL(10,2) NOT NULL CHECK (UnitPrice >= 0),
    CONSTRAINT PK_OrderLines PRIMARY KEY (OrderNo, ProductID)
);

CREATE TABLE dbo.FollowUp (
    FollowUpID INT IDENTITY(1,1) PRIMARY KEY,
    OrderNo    INT NOT NULL REFERENCES dbo.Orders(OrderNo),
    Reason     NVARCHAR(200) NOT NULL,
    CreatedAt  DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

-- ---- Sample data ----
INSERT INTO dbo.Suppliers (SupplierName, ContactEmail) VALUES
 (N'Acme Foods', N'buy@acme.example'),
 (N'Globex Packs', N'sales@globex.example');

INSERT INTO dbo.Customers (CustomerName, Email, City) VALUES
 (N'Priya Nair',  N'priya@example.com',  N'Chennai'),
 (N'Arun Kumar',  N'arun@example.com',   N'Bengaluru'),
 (N'Sara Thomas', N'sara@example.com',   N'Kochi');

INSERT INTO dbo.Products (ProductName, SupplierID, UnitPrice, CostPrice, StockQty, ReorderLevel, IsActive) VALUES
 (N'Basmati Rice 5kg',  1,  650.00, 480.00, 120, 20, 1),
 (N'Coffee Powder 1kg', 1,  540.00, 390.00,   8, 15, 1),  -- low stock
 (N'Packing Box (L)',   2,   90.00,  55.00, 300, 50, 1),
 (N'Old Gift Hamper',   2,  999.00, 700.00,   5, 10, 0); -- inactive

INSERT INTO dbo.Orders (CustomerID, OrderDate, Status) VALUES
 (1, DATEADD(DAY, -5, SYSDATETIME()), N'Pending'),   -- pending > 3 days (cursor demo)
 (2, DATEADD(DAY, -4, SYSDATETIME()), N'Pending'),   -- pending > 3 days (cursor demo)
 (3, DATEADD(DAY, -1, SYSDATETIME()), N'Packed'),
 (1, SYSDATETIME(),                   N'Shipped');

INSERT INTO dbo.OrderLines (OrderNo, ProductID, Qty, UnitPrice) VALUES
 (1001, 1, 2, 650.00),
 (1002, 3, 10, 90.00),
 (1003, 1, 1, 650.00),
 (1004, 3, 5, 90.00);
GO
