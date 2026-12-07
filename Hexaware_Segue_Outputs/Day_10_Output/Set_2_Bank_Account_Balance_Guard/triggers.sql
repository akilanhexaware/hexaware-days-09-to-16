/* ============================================================================
   Day 10 - Set 2 : Bank Account Balance Guard
   SQL Server 2025 (T-SQL)
   File : triggers.sql
   Covers: AFTER INSERT/UPDATE/DELETE audit trigger on account_transaction +
           INSTEAD OF UPDATE trigger on vw_savings_accounts blocking any
           update that would drive a savings balance negative (THROW).
   Run  : sqlcmd -S <server> -d master -i triggers.sql   (or run in SSMS)
   NOTE : sqlcmd was not available in this environment, so these scripts
          were verified by careful review only, not by live execution.
   ============================================================================ */

IF DB_ID(N'BankGuard') IS NULL
    CREATE DATABASE BankGuard;
GO

USE BankGuard;
GO

/* ------------------------------ Schema ---------------------------------- */

IF OBJECT_ID(N'dbo.transaction_audit', N'U') IS NOT NULL DROP TABLE dbo.transaction_audit;
IF OBJECT_ID(N'dbo.account_transaction', N'U') IS NOT NULL DROP TABLE dbo.account_transaction;
IF OBJECT_ID(N'dbo.bank_account', N'U') IS NOT NULL DROP TABLE dbo.bank_account;
IF OBJECT_ID(N'dbo.vw_savings_accounts', N'V') IS NOT NULL DROP VIEW dbo.vw_savings_accounts;
GO

CREATE TABLE dbo.bank_account (
    account_id   INT            NOT NULL PRIMARY KEY,
    holder_name  NVARCHAR(100)  NOT NULL,
    account_type NVARCHAR(20)   NOT NULL CHECK (account_type IN (N'savings', N'current')),
    balance      DECIMAL(14,2)  NOT NULL DEFAULT (0)
);
GO

CREATE TABLE dbo.account_transaction (
    txn_id     BIGINT         IDENTITY(1,1) NOT NULL PRIMARY KEY,
    account_id INT            NOT NULL REFERENCES dbo.bank_account (account_id),
    amount     DECIMAL(14,2)  NOT NULL,   -- +credit / -debit
    txn_type   NVARCHAR(20)   NOT NULL CHECK (txn_type IN (N'credit', N'debit')),
    created_at DATETIME2      NOT NULL DEFAULT (SYSDATETIME())
);
GO

-- Immutable audit: rows are only ever INSERTed by the trigger below.
CREATE TABLE dbo.transaction_audit (
    audit_id   BIGINT        IDENTITY(1,1) NOT NULL PRIMARY KEY,
    action     CHAR(6)       NOT NULL CHECK (action IN (N'INSERT', N'UPDATE', N'DELETE')),
    txn_id     BIGINT        NOT NULL,
    account_id INT           NOT NULL,
    old_amount DECIMAL(14,2) NULL,
    new_amount DECIMAL(14,2) NULL,
    changed_by SYSNAME       NOT NULL DEFAULT (SUSER_SNAME()),
    changed_at DATETIME2     NOT NULL DEFAULT (SYSDATETIME())
);
GO

DENY UPDATE, DELETE ON dbo.transaction_audit TO PUBLIC;
GO

/* Sample accounts: five savings accounts used by the batch test. */
INSERT INTO dbo.bank_account (account_id, holder_name, account_type, balance) VALUES
    (1, N'Asha Menon',  N'savings', 10000.00),
    (2, N'Ravi Kumar',  N'savings',  5000.00),
    (3, N'Zoya Sheikh', N'savings',   800.00),
    (4, N'Dev Patel',   N'savings', 12000.00),
    (5, N'Mira Nair',   N'current',  3000.00);
GO

/* Editable view of savings accounts (Task 2 target). */
CREATE VIEW dbo.vw_savings_accounts
AS
SELECT account_id, holder_name, account_type, balance
FROM dbo.bank_account
WHERE account_type = N'savings';
GO

/* ------------- Trigger 1 : AFTER audit on account_transaction ------------ */
/* One trigger covers all three actions; each branch is set-based so a
   multi-row INSERT/UPDATE/DELETE writes one audit row per affected txn. */

IF OBJECT_ID(N'dbo.trg_account_transaction_audit', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_account_transaction_audit;
GO

CREATE TRIGGER dbo.trg_account_transaction_audit
ON dbo.account_transaction
AFTER INSERT, UPDATE, DELETE
AS
BEGIN
    SET NOCOUNT ON;

    -- INSERTED rows (covers INSERT and the new side of UPDATE)
    INSERT INTO dbo.transaction_audit (action, txn_id, account_id, old_amount, new_amount)
    SELECT CASE WHEN d.txn_id IS NULL THEN N'INSERT' ELSE N'UPDATE' END,
           i.txn_id, i.account_id, d.amount, i.amount
    FROM inserted AS i
    LEFT JOIN deleted AS d ON d.txn_id = i.txn_id;

    -- DELETED-only rows (pure DELETEs; UPDATEs already handled above)
    INSERT INTO dbo.transaction_audit (action, txn_id, account_id, old_amount, new_amount)
    SELECT N'DELETE', d.txn_id, d.account_id, d.amount, NULL
    FROM deleted AS d
    LEFT JOIN inserted AS i ON i.txn_id = d.txn_id
    WHERE i.txn_id IS NULL;
END;
GO

/* -------- Trigger 2 : INSTEAD OF UPDATE on the savings view --------------- */
/* Blocks (whole statement) any update that would make a savings balance
   negative, and raises a clear error with THROW. Multi-row safe: the check
   runs over the full inserted set before anything is written. */

IF OBJECT_ID(N'dbo.trg_vw_savings_no_negative', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_vw_savings_no_negative;
GO

CREATE TRIGGER dbo.trg_vw_savings_no_negative
ON dbo.vw_savings_accounts
INSTEAD OF UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- Reject the whole statement if ANY savings row would go negative.
    IF EXISTS (SELECT 1 FROM inserted WHERE balance < 0)
    BEGIN
        ;THROW 50002,
              N'Update rejected: a savings account balance cannot go negative. No rows were changed.',
              1;
    END

    -- All rows are safe: apply the update to the base table.
    UPDATE b
    SET b.holder_name  = i.holder_name,
        b.account_type = i.account_type,
        b.balance      = i.balance
    FROM dbo.bank_account AS b
    INNER JOIN inserted AS i
        ON i.account_id = b.account_id
    WHERE b.account_type = N'savings';
END;
GO
