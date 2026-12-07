-- =====================================================================
-- Day 09 | Set 3 Telecom Low-Balance Follow-up : PROCEDURE + FUNCTIONS
-- Task 2: usp_Recharge (validates amount + plan, txn update + history
--   insert, new balance via OUTPUT param).
-- Task 3: fn_ValidityDaysLeft (scalar) + TVF of last five recharges.
-- =====================================================================
USE TelecomPrepaid;
GO

-- ---------------------------------------------------------------- Task 2
IF OBJECT_ID(N'dbo.usp_Recharge', N'P') IS NOT NULL DROP PROCEDURE dbo.usp_Recharge;
GO
CREATE PROCEDURE dbo.usp_Recharge
    @SubscriberID INT,
    @PlanID       INT,
    @Amount       DECIMAL(10,2),
    @NewBalance   DECIMAL(10,2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @NewBalance = NULL;

    -- Validation: amount positive, subscriber prepaid, plan exists ...
    IF @Amount IS NULL OR @Amount <= 0
        THROW 50021, N'Recharge amount must be positive.', 1;

    DECLARE @SubType NVARCHAR(10);
    SELECT @SubType = SubType FROM dbo.Subscribers WITH (UPDLOCK, HOLDLOCK)
    WHERE SubscriberID = @SubscriberID;
    IF @SubType IS NULL
        THROW 50022, N'Subscriber does not exist.', 1;
    IF @SubType <> N'Prepaid'
        THROW 50023, N'Only prepaid subscribers can be recharged.', 1;

    DECLARE @MinAmount DECIMAL(10,2), @ValidityDays INT;
    SELECT @MinAmount = MinAmount, @ValidityDays = ValidityDays
    FROM   dbo.Plans WHERE PlanID = @PlanID;
    IF @MinAmount IS NULL
        THROW 50024, N'Plan does not exist.', 1;
    IF @Amount < @MinAmount
        THROW 50025, N'Amount is below the plan minimum.', 1;

    BEGIN TRY
        BEGIN TRANSACTION;

        UPDATE dbo.Subscribers
        SET Balance  = Balance + @Amount,
            PlanID   = @PlanID,
            ValidTill = CAST(DATEADD(DAY, @ValidityDays, GETDATE()) AS DATE)
        WHERE SubscriberID = @SubscriberID;

        INSERT INTO dbo.RechargeHistory (SubscriberID, Amount)
        VALUES (@SubscriberID, @Amount);

        SELECT @NewBalance = Balance FROM dbo.Subscribers
        WHERE SubscriberID = @SubscriberID;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        SET @NewBalance = NULL;
        THROW;
    END CATCH;
END;
GO

-- Demo:
-- DECLARE @Bal DECIMAL(10,2);
-- EXEC dbo.usp_Recharge @SubscriberID = 7001, @PlanID = 1, @Amount = 99, @NewBalance = @Bal OUTPUT;
-- SELECT @Bal AS NewBalance;

-- ---------------------------------------------------------------- Task 3
-- Scalar: days of validity left (0 when already expired, NULL when no plan).
IF OBJECT_ID(N'dbo.fn_ValidityDaysLeft', N'FN') IS NOT NULL DROP FUNCTION dbo.fn_ValidityDaysLeft;
GO
CREATE FUNCTION dbo.fn_ValidityDaysLeft (@SubscriberID INT)
RETURNS INT
AS
BEGIN
    DECLARE @Till DATE;
    SELECT @Till = ValidTill FROM dbo.Subscribers WHERE SubscriberID = @SubscriberID;
    IF @Till IS NULL RETURN NULL;
    DECLARE @D INT = DATEDIFF(DAY, CAST(GETDATE() AS DATE), @Till);
    RETURN CASE WHEN @D < 0 THEN 0 ELSE @D END;
END;
GO

-- Inline TVF: last five recharges of one subscriber (newest first).
IF OBJECT_ID(N'dbo.tvf_LastFiveRecharges', N'IF') IS NOT NULL DROP FUNCTION dbo.tvf_LastFiveRecharges;
GO
CREATE FUNCTION dbo.tvf_LastFiveRecharges (@SubscriberID INT)
RETURNS TABLE
AS
RETURN (
    SELECT TOP (5) RechargeID, Amount, RechargedAt
    FROM   dbo.RechargeHistory
    WHERE  SubscriberID = @SubscriberID
    ORDER  BY RechargedAt DESC
);
GO

-- Demo:
-- SELECT dbo.fn_ValidityDaysLeft(7001) AS DaysLeft7001;
-- SELECT * FROM dbo.tvf_LastFiveRecharges(7001);
GO
