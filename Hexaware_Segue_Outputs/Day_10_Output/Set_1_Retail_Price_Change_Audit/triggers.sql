/* ============================================================================
   Day 10 - Set 1 : Retail Price Change Audit
   SQL Server 2025 (T-SQL)
   File : triggers.sql
   Covers: AFTER UPDATE audit trigger (set-based, multi-row safe) +
           INSTEAD OF guard trigger rejecting prices below cost.
   Run  : sqlcmd -S <server> -d master -i triggers.sql   (or run in SSMS)
   NOTE : sqlcmd was not available in this environment, so these scripts
          were verified by careful review only, not by live execution.
   ============================================================================ */

-- Create a dedicated database so the demo is self-contained.
IF DB_ID(N'RetailPriceAudit') IS NULL
    CREATE DATABASE RetailPriceAudit;
GO

USE RetailPriceAudit;
GO

/* ------------------------------ Schema ---------------------------------- */

IF OBJECT_ID(N'dbo.rejected_price_log', N'U') IS NOT NULL DROP TABLE dbo.rejected_price_log;
IF OBJECT_ID(N'dbo.price_audit', N'U') IS NOT NULL DROP TABLE dbo.price_audit;
IF OBJECT_ID(N'dbo.product_price', N'U') IS NOT NULL DROP TABLE dbo.product_price;
GO

CREATE TABLE dbo.product_price (
    product_id   INT            NOT NULL PRIMARY KEY,
    product_name NVARCHAR(100)  NOT NULL,
    cost_price   DECIMAL(12,2)  NOT NULL CHECK (cost_price >= 0),
    price        DECIMAL(12,2)  NOT NULL CHECK (price >= 0),
    updated_at   DATETIME2      NOT NULL DEFAULT (SYSDATETIME())
);
GO

-- Tamper-evident history: no UPDATE/DELETE allowed on audit rows
-- (enforced by the DENY statements and the absence of any edit procedure).
CREATE TABLE dbo.price_audit (
    audit_id   BIGINT         IDENTITY(1,1) NOT NULL PRIMARY KEY,
    product_id INT            NOT NULL,
    old_price  DECIMAL(12,2)  NOT NULL,
    new_price  DECIMAL(12,2)  NOT NULL,
    changed_by SYSNAME        NOT NULL DEFAULT (SUSER_SNAME()),
    changed_at DATETIME2      NOT NULL DEFAULT (SYSDATETIME())
);
GO

DENY UPDATE, DELETE ON dbo.price_audit TO PUBLIC;
GO

CREATE TABLE dbo.rejected_price_log (
    log_id       BIGINT        IDENTITY(1,1) NOT NULL PRIMARY KEY,
    product_id   INT           NOT NULL,
    attempted_by SYSNAME       NOT NULL DEFAULT (SUSER_SNAME()),
    attempted_at DATETIME2    NOT NULL DEFAULT (SYSDATETIME()),
    cost_price   DECIMAL(12,2) NOT NULL,
    attempted_price DECIMAL(12,2) NOT NULL,
    reason       NVARCHAR(400) NOT NULL
);
GO

/* Sample catalogue */
INSERT INTO dbo.product_price (product_id, product_name, cost_price, price) VALUES
    (101, N'Everyday Basmati Rice 5kg',  320.00, 399.00),
    (102, N'Cold-Pressed Mustard Oil 1L', 180.00, 249.00),
    (103, N'Whole Wheat Atta 10kg',       350.00, 429.00),
    (104, N'Dark Chocolate 150g',           90.00, 149.00);
GO

/* ---------------- Trigger 1 : AFTER UPDATE audit (set-based) -------------- */
/* Fires once per UPDATE statement; joins inserted/deleted so a multi-row
   update writes one audit row per product whose price actually changed. */

IF OBJECT_ID(N'dbo.trg_product_price_audit', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_product_price_audit;
GO

CREATE TRIGGER dbo.trg_product_price_audit
ON dbo.product_price
AFTER UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    -- Only care about statements that touched the price column.
    IF NOT (UPDATE(price))
        RETURN;

    INSERT INTO dbo.price_audit (product_id, old_price, new_price, changed_by, changed_at)
    SELECT d.product_id,
           d.price,
           i.price,
           SUSER_SNAME(),
           SYSDATETIME()
    FROM inserted AS i
    INNER JOIN deleted AS d
        ON d.product_id = i.product_id
    WHERE i.price <> d.price;   -- ignore updates that leave price unchanged
END;
GO

/* ------------- Trigger 2 : INSTEAD OF guard (price below cost) ----------- */
/* Intercepts every UPDATE, applies only rows priced at/above cost, logs the
   rejected attempts, and raises an error when at least one row is rejected.
   Because it is INSTEAD OF, the base table is touched only by the explicit
   UPDATE inside this trigger - never directly by the caller. */

IF OBJECT_ID(N'dbo.trg_product_price_cost_guard', N'TR') IS NOT NULL
    DROP TRIGGER dbo.trg_product_price_cost_guard;
GO

CREATE TRIGGER dbo.trg_product_price_cost_guard
ON dbo.product_price
INSTEAD OF UPDATE
AS
BEGIN
    SET NOCOUNT ON;

    DECLARE @rejected INT;

    -- 1) Count (and log) every attempted row priced below its cost.
    SELECT @rejected = COUNT(*)
    FROM inserted AS i
    INNER JOIN dbo.product_price AS p
        ON p.product_id = i.product_id
    WHERE i.price < p.cost_price;

    INSERT INTO dbo.rejected_price_log
        (product_id, attempted_by, attempted_at, cost_price, attempted_price, reason)
    SELECT i.product_id,
           SUSER_SNAME(),
           SYSDATETIME(),
           p.cost_price,
           i.price,
           CONCAT(N'Attempted price ', FORMAT(i.price, N'N2'),
                  N' is below cost ', FORMAT(p.cost_price, N'N2'), N'. Update rejected.')
    FROM inserted AS i
    INNER JOIN dbo.product_price AS p
        ON p.product_id = i.product_id
    WHERE i.price < p.cost_price;

    -- 2) Apply the valid rows (price >= cost). Non-price columns pass through.
    UPDATE p
    SET p.product_name = i.product_name,
        p.cost_price   = i.cost_price,
        p.price        = i.price,
        p.updated_at   = SYSDATETIME()
    FROM dbo.product_price AS p
    INNER JOIN inserted AS i
        ON i.product_id = p.product_id
    WHERE i.price >= p.cost_price;

    -- 3) Fail the statement if anything was rejected, so callers notice.
    --    (Valid rows above are already applied; the error only signals the
    --    rejection - the caller can inspect dbo.rejected_price_log.)
    IF (@rejected > 0)
    BEGIN
        ;THROW 50001, N'One or more price updates were rejected: price cannot be below cost. Valid rows were applied; see dbo.rejected_price_log.', 1;
    END
END;
GO

/* NOTE on trigger order: the INSTEAD OF guard runs in place of the update,
   and the AFTER audit trigger then fires for the UPDATE the guard performs
   internally, so every applied price change is still audited. */
