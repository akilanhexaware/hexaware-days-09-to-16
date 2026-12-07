/* ============================================================================
   Day 10 - Set 3 : Hospital Bed Capacity Control
   File : test_evidence.sql  (Task 3 - multi-row insert behaviour)
   Run  : sqlcmd -S <server> -d HospitalCapacity -i test_evidence.sql
   ============================================================================ */

USE HospitalCapacity;
GO

/* ---------- Test 1 : single admission to a ward with space (passes) ------ */
INSERT INTO dbo.admission (ward_id, patient_name) VALUES (2, N'Kiran Rao');
GO

-- Evidence 1a: occupancy of ward 2 rose 2 -> 3; audit holds one INSERT row.
SELECT ward_id, ward_name, capacity, occupied_beds FROM dbo.ward ORDER BY ward_id;
GO

SELECT audit_id, action, admission_id, ward_id, patient_name
FROM dbo.admission_audit ORDER BY audit_id;
GO

/* ---------- Test 2 : single admission to the FULL ward (rejected) --------- */
-- Ward 1 is 4/4. Expected: error 50003, no admission row, occupancy unchanged.
INSERT INTO dbo.admission (ward_id, patient_name) VALUES (1, N'Test Patient Full');
GO

-- Evidence 2: ward 1 still 4/4; no admission for 'Test Patient Full'.
SELECT ward_id, capacity, occupied_beds FROM dbo.ward WHERE ward_id = 1;
GO

SELECT COUNT(*) AS rows_for_rejected_patient
FROM dbo.admission WHERE patient_name = N'Test Patient Full';
GO

/* ---------- Test 3 : multi-row insert where ONE row exceeds capacity ------ */
-- Ward 2 has room (3/6 after Test 1) but ward 1 is full, so the whole
-- statement must fail: error 50003 names ward 1, NEITHER patient is stored,
-- and ward 2 occupancy is unchanged (all-or-nothing behaviour).
INSERT INTO dbo.admission (ward_id, patient_name) VALUES
    (2, N'Multi Ok Patient'),
    (1, N'Multi Overflow Patient');
GO

-- Evidence 3a: neither patient exists (statement was atomic).
SELECT patient_name, ward_id FROM dbo.admission
WHERE patient_name IN (N'Multi Ok Patient', N'Multi Overflow Patient');
GO

-- Evidence 3b: ward 2 occupancy unchanged; Evidence 3c: audit gained no rows
-- for either patient.
SELECT ward_id, capacity, occupied_beds FROM dbo.ward ORDER BY ward_id;
GO

SELECT COUNT(*) AS audit_rows_for_multi
FROM dbo.admission_audit
WHERE patient_name IN (N'Multi Ok Patient', N'Multi Overflow Patient');
GO

/* ---------- Discussion (Task 3) ------------------------------------------
   The guard trigger rejects the ENTIRE multi-row statement when any row
   overflows its ward (THROW rolls the statement back), so a valid row
   bundled with an invalid one is lost too. That is the safe default for bed
   control - a half-applied batch would silently misstate occupancy - but it
   means callers must either pre-validate the batch or insert ward-by-ward and
   handle error 50003 per ward. An alternative "partial apply" design (admit
   the fitting rows, reject the rest, as in Set 1's price guard) is possible
   but dangerous here: occupancy bookkeeping and caller expectations diverge.
   -------------------------------------------------------------------------- */

/* ---------- Test 4 : discharge update + delete also audited --------------- */
UPDATE dbo.admission
SET discharged_at = SYSDATETIME()
WHERE patient_name = N'Kiran Rao';
GO

DELETE FROM dbo.admission WHERE patient_name = N'Kiran Rao';
GO

-- Evidence 4: UPDATE and DELETE rows present in the audit history.
SELECT action, admission_id, ward_id, patient_name
FROM dbo.admission_audit
WHERE patient_name = N'Kiran Rao'
ORDER BY audit_id;
GO
