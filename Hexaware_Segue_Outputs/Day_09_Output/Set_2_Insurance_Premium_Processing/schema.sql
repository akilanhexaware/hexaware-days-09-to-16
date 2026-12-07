-- =====================================================================
-- Day 09 | Set 2 Insurance Premium Processing : SCHEMA (SQL Server 2025)
-- =====================================================================

IF DB_ID(N'InsuranceRenewals') IS NULL
    CREATE DATABASE InsuranceRenewals;
GO
USE InsuranceRenewals;
GO

IF OBJECT_ID(N'dbo.PremiumAudit', N'U') IS NOT NULL DROP TABLE dbo.PremiumAudit;
IF OBJECT_ID(N'dbo.LapsedLog', N'U') IS NOT NULL DROP TABLE dbo.LapsedLog;
IF OBJECT_ID(N'dbo.Claims', N'U') IS NOT NULL DROP TABLE dbo.Claims;
IF OBJECT_ID(N'dbo.Policies', N'U') IS NOT NULL DROP TABLE dbo.Policies;
IF OBJECT_ID(N'dbo.Customers', N'U') IS NOT NULL DROP TABLE dbo.Customers;
IF OBJECT_ID(N'dbo.Agents', N'U') IS NOT NULL DROP TABLE dbo.Agents;
GO

CREATE TABLE dbo.Agents (
    AgentID   INT IDENTITY(1,1) PRIMARY KEY,
    AgentName NVARCHAR(100) NOT NULL
);

CREATE TABLE dbo.Customers (
    CustomerID   INT IDENTITY(1,1) PRIMARY KEY,
    CustomerName NVARCHAR(100) NOT NULL,
    Email        NVARCHAR(100) NOT NULL,
    PanNumber    NVARCHAR(20)  NULL,   -- sensitive: hidden by views
    BankAccount  NVARCHAR(30)  NULL    -- sensitive: hidden by views
);

CREATE TABLE dbo.Policies (
    PolicyID    INT IDENTITY(5001,1) PRIMARY KEY,
    CustomerID  INT NOT NULL REFERENCES dbo.Customers(CustomerID),
    AgentID     INT NOT NULL REFERENCES dbo.Agents(AgentID),
    PlanName    NVARCHAR(60) NOT NULL,
    Premium     DECIMAL(10,2) NOT NULL CHECK (Premium > 0),
    DueDate     DATE NOT NULL,
    Status      NVARCHAR(20) NOT NULL DEFAULT N'Active'
                CHECK (Status IN (N'Active', N'Lapsed', N'Renewed', N'Cancelled')),
    ClaimFreeYears INT NOT NULL DEFAULT 0 CHECK (ClaimFreeYears >= 0)
);

CREATE TABLE dbo.Claims (
    ClaimID   INT IDENTITY(1,1) PRIMARY KEY,
    PolicyID  INT NOT NULL REFERENCES dbo.Policies(PolicyID),
    ClaimDate DATE NOT NULL DEFAULT CAST(GETDATE() AS DATE),
    Status    NVARCHAR(20) NOT NULL DEFAULT N'Pending'
              CHECK (Status IN (N'Pending', N'Approved', N'Rejected'))
);

CREATE TABLE dbo.PremiumAudit (
    AuditID   INT IDENTITY(1,1) PRIMARY KEY,
    PolicyID  INT NOT NULL REFERENCES dbo.Policies(PolicyID),
    OldPremium DECIMAL(10,2) NOT NULL,
    NewPremium DECIMAL(10,2) NOT NULL,
    RenewedAt DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);

CREATE TABLE dbo.LapsedLog (
    LogID     INT IDENTITY(1,1) PRIMARY KEY,
    PolicyID  INT NOT NULL REFERENCES dbo.Policies(PolicyID),
    LoggedAt  DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    Note      NVARCHAR(200) NOT NULL
);
GO

INSERT INTO dbo.Agents (AgentName) VALUES (N'K. Menon'), (N'R. Iyer');
INSERT INTO dbo.Customers (CustomerName, Email, PanNumber, BankAccount) VALUES
 (N'Deepa Rao',   N'deepa@example.com',   N'ABCDE1234F', N'5010001111'),
 (N'Mohan Lal',   N'mohan@example.com',   N'FGHIJ5678K', N'5010002222'),
 (N'Kavya Singh', N'kavya@example.com',   N'LMNOP9012Q', N'5010003333');

INSERT INTO dbo.Policies (CustomerID, AgentID, PlanName, Premium, DueDate, Status, ClaimFreeYears) VALUES
 (1, 1, N'Health Plus', 12000.00, CAST(DATEADD(DAY, 20, GETDATE()) AS DATE), N'Active', 3),  -- due in 30d
 (2, 1, N'Motor Secure', 8500.00, CAST(DATEADD(DAY, -40, GETDATE()) AS DATE), N'Active', 0), -- overdue -> Lapsed demo
 (3, 2, N'Life Guard',  25000.00, CAST(DATEADD(DAY, 10, GETDATE()) AS DATE), N'Active', 5),  -- due in 30d
 (2, 2, N'Travel Care',   3000.00, CAST(DATEADD(DAY, -60, GETDATE()) AS DATE), N'Active', 1); -- overdue -> Lapsed demo

INSERT INTO dbo.Claims (PolicyID, Status) VALUES (5002, N'Pending');  -- blocks renewal of 5002
GO
