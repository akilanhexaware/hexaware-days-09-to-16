-- =====================================================================
-- Day 09 | Set 3 Telecom Low-Balance Follow-up : SCHEMA (SQL Server 2025)
-- =====================================================================

IF DB_ID(N'TelecomPrepaid') IS NULL
    CREATE DATABASE TelecomPrepaid;
GO
USE TelecomPrepaid;
GO

IF OBJECT_ID(N'dbo.Notifications', N'U') IS NOT NULL DROP TABLE dbo.Notifications;
IF OBJECT_ID(N'dbo.RechargeHistory', N'U') IS NOT NULL DROP TABLE dbo.RechargeHistory;
IF OBJECT_ID(N'dbo.Subscribers', N'U') IS NOT NULL DROP TABLE dbo.Subscribers;
IF OBJECT_ID(N'dbo.Plans', N'U') IS NOT NULL DROP TABLE dbo.Plans;
GO

CREATE TABLE dbo.Plans (
    PlanID     INT IDENTITY(1,1) PRIMARY KEY,
    PlanName   NVARCHAR(60) NOT NULL,
    MinAmount  DECIMAL(10,2) NOT NULL CHECK (MinAmount > 0),
    ValidityDays INT NOT NULL CHECK (ValidityDays > 0)
);

CREATE TABLE dbo.Subscribers (
    SubscriberID INT IDENTITY(7001,1) PRIMARY KEY,
    MobileNo     NVARCHAR(15) NOT NULL UNIQUE,
    SubName      NVARCHAR(100) NOT NULL,
    SubType      NVARCHAR(10) NOT NULL CHECK (SubType IN (N'Prepaid', N'Postpaid')),
    Balance      DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (Balance >= 0),
    PlanID       INT NULL REFERENCES dbo.Plans(PlanID),
    ValidTill    DATE NULL
);

CREATE TABLE dbo.RechargeHistory (
    RechargeID   INT IDENTITY(1,1) PRIMARY KEY,
    SubscriberID INT NOT NULL REFERENCES dbo.Subscribers(SubscriberID),
    Amount       DECIMAL(10,2) NOT NULL CHECK (Amount > 0),
    RechargedAt  DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);

CREATE TABLE dbo.Notifications (
    NotificationID INT IDENTITY(1,1) PRIMARY KEY,
    SubscriberID   INT NOT NULL REFERENCES dbo.Subscribers(SubscriberID),
    Message        NVARCHAR(200) NOT NULL,
    IsRead         BIT NOT NULL DEFAULT 0,
    CreatedAt      DATETIME2 NOT NULL DEFAULT SYSDATETIME()
);
GO

INSERT INTO dbo.Plans (PlanName, MinAmount, ValidityDays) VALUES
 (N'Talk 99',   99.00, 28),
 (N'Data 239', 239.00, 28),
 (N'Annual 999', 999.00, 365);

INSERT INTO dbo.Subscribers (MobileNo, SubName, SubType, Balance, PlanID, ValidTill) VALUES
 (N'9840010001', N'Vel Murugan', N'Prepaid',   30.00, 1, CAST(DATEADD(DAY,  5, GETDATE()) AS DATE)),  -- below 50
 (N'9840010002', N'Anitha R',    N'Prepaid',  120.00, 2, CAST(DATEADD(DAY, 20, GETDATE()) AS DATE)),
 (N'9840010003', N'John D',      N'Postpaid',   0.00, NULL, NULL),                                    -- hidden from prepaid views
 (N'9840010004', N'Kiran S',     N'Prepaid',   12.50, 1, CAST(DATEADD(DAY, -2, GETDATE()) AS DATE)),  -- below 50
 (N'9840010005', N'Meera P',     N'Prepaid',  200.00, 3, CAST(DATEADD(DAY, 300, GETDATE()) AS DATE));

INSERT INTO dbo.RechargeHistory (SubscriberID, Amount, RechargedAt) VALUES
 (7001, 99.00, DATEADD(DAY, -23, SYSDATETIME())),
 (7001, 99.00, DATEADD(DAY, -51, SYSDATETIME())),
 (7002, 239.00, DATEADD(DAY, -8, SYSDATETIME())),
 (7004, 99.00, DATEADD(DAY, -30, SYSDATETIME())),
 (7005, 999.00, DATEADD(DAY, -65, SYSDATETIME()));
GO
