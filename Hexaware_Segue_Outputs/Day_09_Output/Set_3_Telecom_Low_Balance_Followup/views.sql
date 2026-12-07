-- =====================================================================
-- Day 09 | Set 3 Telecom Low-Balance Follow-up : VIEWS (T-SQL)
-- Task 1: vw_prepaid_subscribers + vw_recharge_summary; row-level hiding
-- of postpaid users via the prepaid view.
-- =====================================================================
USE TelecomPrepaid;
GO

-- 1a. Prepaid-only view: postpaid rows are invisible through this view
--     (row-level hiding without exposing SubType filtering to callers).
IF OBJECT_ID(N'dbo.vw_prepaid_subscribers', N'V') IS NOT NULL DROP VIEW dbo.vw_prepaid_subscribers;
GO
CREATE VIEW dbo.vw_prepaid_subscribers
AS
SELECT SubscriberID, MobileNo, SubName, Balance, PlanID, ValidTill
FROM   dbo.Subscribers
WHERE  SubType = N'Prepaid';
GO

-- 1b. Recharge summary per prepaid subscriber.
IF OBJECT_ID(N'dbo.vw_recharge_summary', N'V') IS NOT NULL DROP VIEW dbo.vw_recharge_summary;
GO
CREATE VIEW dbo.vw_recharge_summary
AS
SELECT s.SubscriberID,
       s.SubName,
       s.Balance,
       COUNT(h.RechargeID)            AS RechargeCount,
       ISNULL(SUM(h.Amount), 0)       AS TotalRecharged,
       MAX(h.RechargedAt)             AS LastRechargeAt
FROM   dbo.vw_prepaid_subscribers AS s
LEFT JOIN dbo.RechargeHistory AS h ON h.SubscriberID = s.SubscriberID
GROUP  BY s.SubscriberID, s.SubName, s.Balance;
GO

-- Demo:
SELECT * FROM dbo.vw_prepaid_subscribers ORDER BY SubscriberID;  -- no postpaid row 7003
SELECT * FROM dbo.vw_recharge_summary ORDER BY SubscriberID;
GO
