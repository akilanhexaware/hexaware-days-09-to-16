-- Set 2: Bank Transfer Service with Concurrency (SQL Server / T-SQL)
-- NOTE: SQL Server (sqlcmd) was not available in this environment, so this
-- script was verified by careful review only, not by live execution.
-- Run with: sqlcmd -S <server> -d BankDB -i schema.sql

IF DB_ID('BankDB') IS NULL
    CREATE DATABASE BankDB;
GO
USE BankDB;
GO

IF OBJECT_ID('dbo.Transfers', 'U') IS NOT NULL DROP TABLE dbo.Transfers;
IF OBJECT_ID('dbo.Accounts', 'U') IS NOT NULL DROP TABLE dbo.Accounts;
GO

CREATE TABLE dbo.Accounts (
    account_id INT IDENTITY(1,1) PRIMARY KEY,
    holder     NVARCHAR(100) NOT NULL,
    balance    DECIMAL(12,2) NOT NULL CHECK (balance >= 0)
);

CREATE TABLE dbo.Transfers (
    transfer_id INT IDENTITY(1,1) PRIMARY KEY,
    from_acct   INT NOT NULL REFERENCES dbo.Accounts(account_id),
    to_acct     INT NOT NULL REFERENCES dbo.Accounts(account_id),
    amount      DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    status      NVARCHAR(20) NOT NULL DEFAULT 'POSTED',
    created_at  DATETIME2 NOT NULL DEFAULT SYSDATETIME(),
    CHECK (from_acct <> to_acct)
);

INSERT INTO dbo.Accounts (holder, balance) VALUES
    ('Asha', 10000.00),
    ('Ravi',  5000.00);
GO

-- Atomic funds transfer: debit + credit + audit row, or full rollback.
-- @status: 0 = ok, 1 = bad amount, 2 = account missing, 3 = insufficient funds.
IF OBJECT_ID('dbo.usp_TransferFunds', 'P') IS NOT NULL DROP PROCEDURE dbo.usp_TransferFunds;
GO
CREATE PROCEDURE dbo.usp_TransferFunds
    @from_acct INT,
    @to_acct   INT,
    @amount    DECIMAL(12,2),
    @status    INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @status = 0;
    BEGIN TRY
        BEGIN TRANSACTION;
        IF @amount IS NULL OR @amount <= 0
        BEGIN SET @status = 1; ROLLBACK TRANSACTION; RETURN; END
        IF @from_acct = @to_acct
        BEGIN SET @status = 1; ROLLBACK TRANSACTION; RETURN; END
        UPDATE dbo.Accounts WITH (UPDLOCK, HOLDLOCK)
        SET balance = balance - @amount
        WHERE account_id = @from_acct AND balance >= @amount;
        IF @@ROWCOUNT = 0
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM dbo.Accounts WHERE account_id = @from_acct)
                OR NOT EXISTS (SELECT 1 FROM dbo.Accounts WHERE account_id = @to_acct)
                SET @status = 2;
            ELSE
                SET @status = 3;
            ROLLBACK TRANSACTION;
            RETURN;
        END
        UPDATE dbo.Accounts SET balance = balance + @amount
        WHERE account_id = @to_acct;
        IF @@ROWCOUNT = 0
        BEGIN SET @status = 2; ROLLBACK TRANSACTION; RETURN; END
        INSERT INTO dbo.Transfers (from_acct, to_acct, amount) VALUES (@from_acct, @to_acct, @amount);
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END;
GO
