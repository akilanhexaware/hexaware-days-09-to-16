/* ============================================================================
   Day 10 - Set 1 : Retail Price Change Audit
   File : test_evidence.sql  (Task 3 - single-row and multi-row test evidence)
   Run  : sqlcmd -S <server> -d RetailPriceAudit -i test_evidence.sql
   Each SELECT below is the evidence to submit; expected results are noted.
   ============================================================================ */

USE RetailPriceAudit;
GO

/* ---------- Test 1 : single-row valid price update ---------------------- */
UPDATE dbo.product_price SET price = 419.00 WHERE product_id = 101;
GO

-- Evidence 1a: exactly one audit row for product 101 (old 399 -> new 419).
SELECT audit_id, product_id, old_price, new_price, changed_by, changed_at
FROM dbo.price_audit
WHERE product_id = 101
ORDER BY audit_id;
GO

/* ---------- Test 2 : multi-row valid price update ----------------------- */
UPDATE dbo.product_price SET price = price + 10.00 WHERE product_id IN (102, 103, 104);
GO

-- Evidence 2a: three new audit rows, one per product (set-based proof).
SELECT audit_id, product_id, old_price, new_price
FROM dbo.price_audit
ORDER BY audit_id;
GO

/* ---------- Test 3 : single-row price below cost (must be rejected) ------ */
-- Expected: error 50001, price of product 104 unchanged, 1 rejection logged.
UPDATE dbo.product_price SET price = 50.00 WHERE product_id = 104;
GO

-- Evidence 3a: price of product 104 is unchanged (still pre-Test-2 value + 10).
SELECT product_id, product_name, cost_price, price FROM dbo.product_price
WHERE product_id = 104;
GO

-- Evidence 3b: the rejected attempt is logged with user and time.
SELECT log_id, product_id, attempted_by, attempted_at,
       cost_price, attempted_price, reason
FROM dbo.rejected_price_log
ORDER BY log_id;
GO

-- Evidence 3c: no audit row was written for the rejected attempt
-- (audit count for product 104 is still exactly 1, from Test 2).
SELECT COUNT(*) AS audit_rows_for_104
FROM dbo.price_audit WHERE product_id = 104;
GO

/* ---------- Test 4 : multi-row update, one row below cost ---------------- */
-- Product 101 -> valid (439.00 >= cost 320); product 102 -> invalid
-- (100.00 < cost 180). Expected: error 50001; 101 applied AND audited;
-- 102 unchanged and logged in rejected_price_log.
UPDATE dbo.product_price
SET price = CASE WHEN product_id = 101 THEN 439.00 ELSE 100.00 END
WHERE product_id IN (101, 102);
GO

-- Evidence 4a: 101 moved to 439.00, 102 kept its old price.
SELECT product_id, cost_price, price FROM dbo.product_price
WHERE product_id IN (101, 102) ORDER BY product_id;
GO

-- Evidence 4b: latest audit row belongs to 101 only.
SELECT TOP (3) audit_id, product_id, old_price, new_price
FROM dbo.price_audit ORDER BY audit_id DESC;
GO

-- Evidence 4c: latest rejection row belongs to 102.
SELECT TOP (1) log_id, product_id, attempted_price, reason
FROM dbo.rejected_price_log ORDER BY log_id DESC;
GO

/* ---------- Test 5 : update that does not touch price -------------------- */
-- Expected: succeeds, writes NO audit row (trigger returns early).
UPDATE dbo.product_price SET product_name = N'Dark Chocolate 150g (New Pack)'
WHERE product_id = 104;
GO

SELECT COUNT(*) AS total_audit_rows FROM dbo.price_audit;
GO
