-- Global Financial Service Performance
-- SQL Server: data checks and the clean view used by the Power BI report.
-- Source tables: Services_data, Branch_data

-- 1. Null check on key columns
SELECT
    SUM(CASE WHEN service_id  IS NULL THEN 1 ELSE 0 END) AS service_id_null,
    SUM(CASE WHEN client_name IS NULL THEN 1 ELSE 0 END) AS client_name_null
FROM Services_data;

-- 2. Look at the raw tables
SELECT * FROM Services_data;
SELECT * FROM Branch_data;

-- 3. Revenue check: rows where total_revenue does not equal hours * hourly_rate
SELECT service_id, client_name, total_revenue,
       (hours * hourly_rate) AS Total_rev
FROM Services_data
WHERE total_revenue <> (hours * hourly_rate);

-- 4. Clean view: services joined to branches, so each service carries its country and region
CREATE VIEW V_FACT_SERVICE_ANALYSIS AS
SELECT
    S.SERVICE_ID,
    S.SERVICE_TYPE_ID,
    S.CLIENT_NAME,
    S.HOURS,
    CONVERT(DATE, S.SERVICE_DATE, 103) AS SERVICE_DATE,  -- text dd/mm/yyyy to DATE
    S.SERVICE_TIME,
    S.HOURLY_RATE,
    S.TOTAL_REVENUE,
    S.DEPARTMENT,
    S.SERVICE_DESCRIPTION,
    B.COUNTRY,
    B.REGION
FROM Services_data S
LEFT JOIN Branch_data B ON S.branch_id = B.Branch_ID;
