-- =====================================================================
-- Day 09 | Set 2 Insurance Premium Processing : VIEWS (T-SQL)
-- Task 1: vw_policy_due - policies due in 30 days + customer details,
--         WITHOUT sensitive columns (PanNumber, BankAccount).
-- =====================================================================
USE InsuranceRenewals;
GO

IF OBJECT_ID(N'dbo.vw_policy_due', N'V') IS NOT NULL DROP VIEW dbo.vw_policy_due;
GO
CREATE VIEW dbo.vw_policy_due
AS
SELECT p.PolicyID,
       c.CustomerName,
       c.Email,                 -- contact info only; no PAN / bank account
       a.AgentName,
       p.PlanName,
       p.Premium,
       p.DueDate,
       p.Status,
       p.ClaimFreeYears
FROM   dbo.Policies  AS p
JOIN   dbo.Customers AS c ON c.CustomerID = p.CustomerID
JOIN   dbo.Agents    AS a ON a.AgentID = p.AgentID
WHERE  p.Status = N'Active'
  AND  p.DueDate BETWEEN CAST(GETDATE() AS DATE)
                    AND CAST(DATEADD(DAY, 30, GETDATE()) AS DATE);
GO

-- Demo:
SELECT * FROM dbo.vw_policy_due ORDER BY DueDate;
GO
