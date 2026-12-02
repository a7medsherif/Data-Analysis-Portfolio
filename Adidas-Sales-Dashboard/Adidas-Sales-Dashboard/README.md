# Adidas Sales Dashboard | Power BI

A 4-page Power BI dashboard on Adidas US retail sales (Jan 2020 to Dec 2021): 9,648 invoices, 6 retailers, 50 states and 6 product groups. It shows where sales come from, which retailers and products earn the best margin, and has a hidden "Why" page that breaks operating profit down by region, state and retailer.

[Walkthrough video](Walkthrough.mp4)

---

## Business Questions

- How much did Adidas sell, and how much of it turned into operating profit?
- Which retailers and products sell the most, and which earn the best margin?
- Which sales method (in-store, online, outlet) is the most profitable?
- Which regions and states drive operating profit?

---

## Dashboard Pages

### 1. Home
![Home](Home.png)

A cover page with the headline numbers ($899.9M total sales, 36.9% operating margin, 2.48M units sold) and two buttons that open the Sales and Retailer pages.

### 2. Sales Overview
![Sales Overview](Sales.png)

- **KPI cards:** Total Sales 899.9M, Operating Profit 332.1M, Operating Margin 36.9%, Units Sold 2.5M, Avg Price per Unit 363.
- **Total Sales by Month** (area) and **Operating Margin % by Month** (line with a dashed overall-average line).
- **Total Sales by Sales Method** (donut) with a small table of sales, share and margin per method.
- **Total Sales by Region** (bars).
- **Slicers:** Retailer, Year.

### 3. Retailer & Product Analysis
![Retail](Retail.png)

- **KPI cards:** the same five KPIs, now filtered by the Product and Sales Method slicers.
- **Total Sales and Operating Margin % by Retailer** (columns plus line).
- **Operating Margin % by Product** and **Total Sales by Product** (bars).
- **Bubble chart** of sales, margin and units sold by retailer, with the overall margin as a reference line.

### 4. Why (hidden page)
![Why](Why.png)

Not shown in the page tabs. The user opens it with the "?" button on the side navigation, and a Back button returns to the page they came from. It holds:

- **Operating Margin % by Retailer**, ranked.
- **Decomposition Tree** of Operating Profit (332.1M) by Region, then State, then Retailer.
- KPI cards for Total Sales, Operating Margin % and Units Sold.

---

## Key Insights

- Total sales are **899.9M** with **332.1M** operating profit, a **36.9%** operating margin, on **2.5M** units at an average of **363** per unit.
- **West Gear** sells the most (**243.0M**), followed by **Foot Locker** (220.1M) and **Sports Direct** (182.5M). Together they bring in about 72% of sales.
- Biggest sales do not mean best margin. **Sports Direct** has the top margin (**40.7%**) with only the third-highest sales. West Gear is the largest retailer at 35.3%, and Walmart is lowest on both sales (74.6M) and margin (34.6%).
- **Online** is the smallest channel by sales (**247.7M**, 28%) but the most profitable (**39.0%** margin). **In-store** is the largest (356.6M, 40%) with the lowest margin (35.8%). Outlet sits in between (295.6M, 33%, 36.5%).
- **Men's Street Footwear** leads on both sales (**209M**) and margin (**39.7%**). Women's Apparel is second on both (179M, 38.3%).
- Of the **332.1M** operating profit, the **West** earns **89.6M**, then the Northeast (68.0M), South (61.1M), Southeast (60.6M) and Midwest (52.8M). **California** is the top state in the West at **19.3M**.

---

## Design & Technical Features

- **Dark theme** with a single blue accent for a clean, brand-style look.
- **Page navigation:** custom side-menu buttons (Home, Retail, "?") that jump between pages, and a Back button.
- **Hidden drill-down page** reached from a button, so the main report stays clean.
- **RANKX conditional colors:** a `Retailer Rank` measure drives bar colors, so the top retailer is highlighted automatically.
- **Decomposition Tree** for exploring operating profit by Region > State > Retailer.
- **DAX measures** in a dedicated `_Measures` table: Total Sales, Operating Profit, Operating Margin %, Units Sold, Avg Price per Unit, Transactions, Sales PY, Sales YoY %, % of Total Sales, Retailer Rank, and color and label measures.

---

## Data Model

| Type | Tables |
|------|--------|
| Fact | `Sales` |
| Dimension | `Calendar` |
| Measures | `_Measures` |

---

## Tools & Skills

- **Power BI Desktop** (data model, report design, page navigation, hidden page)
- **DAX** (measures, RANKX, conditional formatting)
- **Dashboard Design** (dark theme, KPI cards, drill-down)

---

## Files in this folder

| File | Description |
|------|-------------|
| `Adidas-Sales.pbix` | The Power BI report |
| `Home.png`, `Sales.png`, `Retail.png`, `Why.png` | Dashboard page screenshots |
| `Walkthrough.mp4` | Dashboard walkthrough video |
