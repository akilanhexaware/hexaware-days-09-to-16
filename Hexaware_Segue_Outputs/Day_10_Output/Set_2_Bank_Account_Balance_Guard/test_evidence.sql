/* ============================================================================
   Day 10 - Set 2 : Bank Account Balance Guard
   File : test_evidence.sql  (Tasks 3 + 4 - batch test and nesting demo)
   Run  : sqlcmd -S <server> -d BankGuard -i test_evidence.sql
   ============================================================================ */

USE BankGuard;
GO

/* ---------- Test 1 : audit trigger on INSERT / UPDATE / DELETE ----------- */
INSERT INTO dbo.account_transaction (account_id, amount, txn_type) VALUES
    (1, 2000.00, N'credit'),
    (2, -500.00, N'debit');
GO

UPDATE dbo.account_transaction SET amount = -600.00 WHERE account_id = 2;
GO

DELETE FROM dbo.account_transaction WHERE account_id = 1;
GO

-- Evidence 1: one row per change - INSERT x2, UPDATE x1, DELETE x1.
SELECT audit_id, action, txn_id, account_id, old_amount, new_amount, changed_by
FROM dbo.transaction_audit
ORDER BY audit_id;
GO

/* ---------- Test 2 : batch update of five accounts, one violates -------- */
-- Account 3 would drop to -200 (800 - 1000): whole statement must fail and
-- NO balance may change (INSTEAD OF trigger throws before writing).
UPDATE dbo.vw_savings_accounts
SET balance = CASE account_id
                  WHEN 1 THEN 9000.00
                  WHEN 2 THEN 4500.00
                  WHEN 3 THEN -200.00   -- violation: savings below zero
                  WHEN 4 THEN 11000.00
                  ELSE balance END
WHERE account_id IN (1, 2, 3, 4, 5);
GO

-- Evidence 2a: error 50002 is raised; Evidence 2b: balances are unchanged.
SELECT account_id, holder_name, account_type, balance
FROM dbo.bank_account
ORDER BY account_id;
GO

/* ---------- Test 3 : valid batch update passes --------------------------- */
UPDATE dbo.vw_savings_accounts
SET balance = balance - 100.00
WHERE account_id IN (1, 2, 4);
GO

-- Evidence 3: three balances each reduced by exactly 100.
SELECT account_id, balance FROM dbo.bank_account ORDER BY account_id;
GO

/* ---------- Test 4 : nested / recursive triggers and loop prevention ----- */
/* Demo: an AFTER trigger that writes back to its own table recurses.
   With RECURSIVE_TRIGGERS OFF (the default), SQL Server stops the chain
   after one level; with it ON, the trigger below would loop until the
   32-level nesting limit aborts the batch with error 217. */

-- How to inspect the current settings:
SELECT name, is_recursive_triggers_on
FROM sys.databases WHERE name = N'BankGuard';
GO

EXEC sp_configure 'nested triggers';
GO

/* Prevention checklist (apply on production databases):
   1. Keep RECURSIVE_TRIGGERS OFF (default): direct self-recursion is blocked.
   2. Keep 'nested triggers' server option at 0 if no chaining is needed, or
      design chains as one-way (audit tables have NO triggers writing back).
   3. Guard with TRIGGER_NESTLEVEL(): e.g.
         IF (TRIGGER_NESTLEVEL() > 1) RETURN;
      at the top of any trigger that might be re-entered.
   4. Never let an audit table's trigger write back to the audited table.
   Our design follows rule 4: transaction_audit has no triggers at all, so
   the audit trigger can never loop back into account_transaction. */
