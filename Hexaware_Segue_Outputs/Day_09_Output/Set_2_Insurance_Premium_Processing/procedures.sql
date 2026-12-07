-- =====================================================================
-- Day 09 | Set 2 Insurance Premium Processing : PROCEDURE + FUNCTIONS
-- Task 2: usp_RenewPolicy (validation + recalc + audit row in one txn).
-- Task 3: fn_PremiumWithNoClaimDiscount (scalar) + TVF of agent quotes.
-- =====================================================================
USE InsuranceRenewals;
GO

-- ---------------------------------------------------------------- Task 2
IF OBJECT_ID(N'dbo.usp_RenewPolicy', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_RenewPolicy;
GO
CREATE PROCEDURE dbo.usp_RenewPolicy
    @PolicyID   INT,
    @NewDueDate DATE = NULL       -- defaults to one year from current due date
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @Status NVARCHAR(20), @OldPremium DECIMAL(10,2),
            @ClaimFreeYears INT, @Due DATE;

    SELECT @Status = Status, @OldPremium = Premium,
           @ClaimFreeYears = ClaimFreeYears, @Due = DueDate
    FROM   dbo.Policies WITH (UPDLOCK, HOLDLOCK)
    WHERE  PolicyID = @PolicyID;

    -- Validation: policy must exist and be Active ...
    IF @Status IS NULL
        THROW 50011, N'Policy does not exist.', 1;
    IF @Status <> N'Active'
        THROW 50012, N'Only Active policies can be renewed.', 1;
    -- ... with no pending claim.
    IF EXISTS (SELECT 1 FROM dbo.Claims
               WHERE PolicyID = @PolicyID AND Status = N'Pending')
        THROW 50013, N'Policy has a pending claim; renewal blocked.', 1;

    -- Premium recalculation: 3% yearly hike minus 2% per claim-free year (max 10%).
    DECLARE @Discount DECIMAL(5,2) =
        CASE WHEN @ClaimFreeYears * 2 > 10 THEN 10 ELSE @ClaimFreeYears * 2 END;
    DECLARE @NewPremium DECIMAL(10,2) =
        ROUND(@OldPremium * 1.03 * (1 - @Discount / 100.0), 2);
    IF @NewDueDate IS NULL
        SET @NewDueDate = DATEADD(YEAR, 1, @Due);

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE dbo.Policies
        SET Premium = @NewPremium,
            DueDate = @NewDueDate,
            ClaimFreeYears = 0
        WHERE PolicyID = @PolicyID;

        INSERT INTO dbo.PremiumAudit (PolicyID, OldPremium, NewPremium)
        VALUES (@PolicyID, @OldPremium, @NewPremium);

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH;
END;
GO

-- Demo:
-- EXEC dbo.usp_RenewPolicy @PolicyID = 5001;                 -- succeeds
-- EXEC dbo.usp_RenewPolicy @PolicyID = 5002;                 -- fails: pending claim
-- SELECT * FROM dbo.PremiumAudit ORDER BY AuditID;

-- ---------------------------------------------------------------- Task 3
-- Scalar: premium after no-claim discount (same rule, reusable in queries).
IF OBJECT_ID(N'dbo.fn_PremiumWithNoClaimDiscount', N'FN') IS NOT NULL DROP FUNCTION dbo.fn_PremiumWithNoClaimDiscount;
GO
CREATE FUNCTION dbo.fn_PremiumWithNoClaimDiscount
(
    @Premium DECIMAL(10,2),
    @ClaimFreeYears INT
)
RETURNS DECIMAL(10,2)
AS
BEGIN
    DECLARE @Disc INT = CASE WHEN @ClaimFreeYears * 2 > 10
                             THEN 10 ELSE @ClaimFreeYears * 2 END;
    RETURN ROUND(@Premium * (1 - @Disc / 100.0), 2);
END;
GO

-- Inline TVF: renewal quotes for every Active policy of one agent.
IF OBJECT_ID(N'dbo.tvf_AgentRenewalQuotes', N'IF') IS NOT NULL DROP FUNCTION dbo.tvf_AgentRenewalQuotes;
GO
CREATE FUNCTION dbo.tvf_AgentRenewalQuotes (@AgentID INT)
RETURNS TABLE
AS
RETURN (
    SELECT p.PolicyID, c.CustomerName, p.PlanName, p.Premium AS CurrentPremium,
           dbo.fn_PremiumWithNoClaimDiscount(p.Premium, p.ClaimFreeYears) AS QuotedPremium,
           p.DueDate
    FROM   dbo.Policies AS p
    JOIN   dbo.Customers AS c ON c.CustomerID = p.CustomerID
    WHERE  p.AgentID = @AgentID AND p.Status = N'Active'
);
GO

-- Demo:
-- SELECT dbo.fn_PremiumWithNoClaimDiscount(12000, 3) AS Discounted;
-- SELECT * FROM dbo.tvf_AgentRenewalQuotes(1);
GO
