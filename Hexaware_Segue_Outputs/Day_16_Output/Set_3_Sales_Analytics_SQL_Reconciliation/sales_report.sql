-- Set 3 - SQL Server equivalents of the Python sales analytics (Day 6 style).
-- T-SQL syntax, reviewed by inspection (sqlcmd unavailable in this environment;
-- not executed against a live SQL Server instance).
-- Assumes: dbo.Sales(order_id, customer, category, qty, price, month, region, city)

-- 1. Revenue per category
SELECT category, ROUND(SUM(qty * price), 2) AS revenue
FROM dbo.Sales WHERE price IS NOT NULL GROUP BY category;

-- 2. Top 5 customers
SELECT TOP 5 customer, ROUND(SUM(qty * price), 2) AS spend
FROM dbo.Sales WHERE price IS NOT NULL
GROUP BY customer ORDER BY spend DESC;

-- 3. High / low value order partition (matches threshold 1000)
SELECT order_id,
       CASE WHEN qty * price >= 1000 THEN 'HIGH' ELSE 'LOW' END AS band
FROM dbo.Sales WHERE price IS NOT NULL;

-- 4. Month-wise sales
SELECT [month], ROUND(SUM(qty * price), 2) AS revenue
FROM dbo.Sales WHERE price IS NOT NULL GROUP BY [month] ORDER BY [month];

-- 5. Repeat customers
SELECT customer FROM dbo.Sales WHERE price IS NOT NULL
GROUP BY customer HAVING COUNT(*) > 1;

-- 6. Average basket
SELECT ROUND(AVG(qty * price * 1.0), 2) AS avg_basket
FROM dbo.Sales WHERE price IS NOT NULL;

-- 7. Region -> city -> order count
SELECT region, city, COUNT(*) AS orders
FROM dbo.Sales WHERE price IS NOT NULL GROUP BY region, city ORDER BY region, city;
