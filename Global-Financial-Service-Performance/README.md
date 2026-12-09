# Global Financial Service Performance | SQL Server + Power BI

A two-page Power BI dashboard on top of a clean SQL Server view. It shows how a global financial services firm earns revenue by country, region and month, and has a What If page to test an hourly rate increase.

[Walkthrough video](Walkthrough.mp4) (40 s, English captions)

---

## Business Questions

- How much revenue, how many service hours and how many clients does the business have?
- Which countries and regions bring in the most revenue?
- How does revenue move month by month, and when does it peak?
- What happens to revenue if the hourly rate goes up, assuming hours and costs stay the same?

---

## Part 1: SQL Server

I started with two raw tables, `Services_data` and `Branch_data`, and prepared the data before it went into Power BI. The full script is in [`V_FACT_SERVICE_ANALYSIS.sql`](V_FACT_SERVICE_ANALYSIS.sql).

1. **Null check.** Counted nulls in the key columns `service_id` and `client_name`.
2. **Revenue check.** Looked for rows where `total_revenue` does not equal `hours * hourly_rate`.
3. **Clean view.** Built `V_FACT_SERVICE_ANALYSIS`, which joins services to branches (`LEFT JOIN` on `branch_id`), so every service carries its `COUNTRY` and `REGION`.
4. **Date type.** Converted `SERVICE_DATE` to a proper `DATE` with `CONVERT(DATE, SERVICE_DATE, 103)`.

![SQL script](SQL-Script.jpeg)

---

## Part 2: Power BI

I imported the view, checked in Power Query that nothing was missing, built a Calendar table and a dedicated `_Measures` table with the DAX measures, and designed the report with one accent color, clean KPI cards and a highlight on the top performer.

### Overview page
![Overview](Overview.jpeg)

- **KPI cards:** Total Revenue 195M, Total Hours 217K, Avg Hourly Rate, Total Clients 4K.
- **Total Revenue by Country:** United Kingdom 74M, United States 49M, China 49M, Nigeria 24M.
- **Total Revenue by Region:** Europe is the largest region at 74M (37.73%).
- **Total Services by Month** and **Total Revenue by Month**.
- **Slicers:** Region, Country, Department, Month.

### What If page
![What If](What-If.jpeg)

- An **Hourly Rate Increase** slider (a What If parameter) tests a higher hourly rate.
- **Project Revenue** is the revenue after the increase. **Extra Revenue** = `[Project Revenue] - [Total Revenue]`, so it starts at 0 and shows only the gain.
- Assumption: the extra revenue comes from a higher hourly rate, with hours and costs staying the same.
- Base revenue is 195M. At **+30%**: Extra Revenue 59M, Project Revenue 254M. At **+35%**: about 68M extra and about 263M. The screenshot above shows **+39%**: Extra Revenue 76M, Project Revenue 271M.
- Two charts compare Project Revenue with Total Revenue, by month and in total.

---

## Key Insights

- The business made **195M** in revenue from **217K** service hours for about **4K** clients.
- The **United Kingdom** is the top country at **74M**, and **Europe** is the top region at about **38%** of revenue.
- A **30% hourly rate increase** adds about **59M** (Project Revenue 254M, from a 195M base), and **35%** adds about **68M** (about 263M), if hours and costs stay the same.
- Revenue is steady through the year. The peak is **March (17.17M)** and the low is **February (14.86M)**. Every other month sits between about 15.7M and 16.8M.

---

## Data Model

| Type | Tables |
|------|--------|
| Fact (SQL view) | `V_FACT_SERVICE_ANALYSIS` |
| Dimension | `Calendar` |
| Parameter | `Hourly Rate Increase` (What If) |
| Measures | `_Measures` (Total Revenue, Total Hours, Total Clients, Total Services, Avg Hourly Rate, Project Revenue, Extra Revenue, YOY Growth %, and more) |

---

## Tools & Skills

- **SQL Server** (data checks, joins, views, type conversion)
- **Power Query** (load checks)
- **Power BI Desktop** and **DAX** (measures, What If parameter)
- **Dashboard Design** (KPI cards, slicers, single accent color)

---

## Files in this folder

| File | Description |
|------|-------------|
| `Global Financial Service Performance.pbix` | The Power BI report (open with Power BI Desktop) |
| `V_FACT_SERVICE_ANALYSIS.sql` | Data checks and the clean view |
| `Overview.jpeg`, `What-If.jpeg` | Dashboard page screenshots |
| `SQL-Script.jpeg` | Screenshot of the SQL script in SQL Server |
| `Walkthrough.mp4` | 40-second video walkthrough with English captions |

---

## Author

**Ahmed Sherif** – Junior Data Analyst, Cairo
🌐 [Portfolio](https://portfolio-ten-dun-3thjhixm23.vercel.app) | 🔗 [LinkedIn](https://www.linkedin.com/in/ahmed-sherif-2465382a6) | 💻 [GitHub](https://github.com/a7medsherif)
