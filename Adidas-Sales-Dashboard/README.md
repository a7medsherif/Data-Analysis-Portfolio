# Adidas Sales Dashboard | Power BI

A 4-page Power BI dashboard I built on Adidas US retail sales, January 2020 to December 2021. The data has 9,648 invoices across 6 retailers, 50 states and 6 product groups. I wanted to answer a simple question as a business would ask it: where do the sales come from, and where does the profit actually come from? Those turned out to be two different answers.

[Walkthrough video](Walkthrough.mp4)

---

## Business Questions

- How much was sold, and how much of it turned into operating profit?
- Which retailers and products sell the most, and which ones earn the best margin?
- Which sales method (in-store, online, outlet) makes the most money per sale?
- Which regions and states bring in the operating profit?

---

## The Data

The source is the Adidas US sales database: one row per invoice, 13 columns (retailer, retailer ID, invoice date, region, state, city, product, price per unit, units sold, total sales, operating profit, operating margin, sales method), 9,648 rows from 2020-01-01 to 2021-12-31.

**Preparing it.** The Excel sheet has a title and a logo above the table, so the real header sits on row 5 and the first column is empty. I worked from a cleaned copy of the sheet: title rows removed, one header row with clean column names, and the right data types (dates as dates, money and units as numbers). It loads into Power BI as one table, `Sales`.

**Checking it before I used it:**

- No null values and no duplicate rows.
- `Operating Profit = Total Sales x Operating Margin` holds on every row, so I trust those three columns together.
- `Price per Unit x Units Sold` does **not** match `Total Sales` on 3,886 rows. On those rows Total Sales is exactly 10 times price x units. Because profit and margin agree with Total Sales on every row, I kept `Total Sales` as it is and did not recompute it from price. It also means `Avg Price per Unit` in my report is `Total Sales / Units Sold`, not an average of the price column.
- 2021 holds 8,346 of the 9,648 rows. In my check, Amazon and most online sales only show up from 2021. So the jump from 2020 (182.1M) to 2021 (717.8M) mostly reflects more data being recorded, not real growth. I did not headline it, and I compare retailers and channels with each other instead.

---

## Data Model

| Type | Table |
|------|-------|
| Fact | `Sales` |
| Dimension | `Calendar` (marked as date table, related to `Sales[Invoice Date]`) |
| Measures | `_Measures` (an empty table that holds only the DAX measures) |

**Main measures:** Total Sales, Operating Profit, Units Sold, Transactions, Operating Margin % (`DIVIDE` of profit by sales), Avg Price per Unit, Avg Sale per Transaction, % of Total Sales (`ALLSELECTED`), Sales PY and Sales YoY %, Retailer Rank (`RANKX`), plus small measures for colors and labels.

---

## Dashboard Pages

### 1. Home
![Home](Home.png)

A cover page: title, the three headline numbers ($899.9M total sales, 36.9% operating margin, 2.48M units) and two buttons, Sales Analysis and Retailer Analysis. I wanted it to feel like a product page and not like a default report.

### 2. Sales Overview
![Sales Overview](Sales.png)

- **KPI cards:** Total Sales 899.9M, Operating Profit 332.1M, Operating Margin 36.9%, Units Sold 2.5M, Avg Price per Unit 363.
- **Total Sales by Month** and **Operating Margin % by Month**, with a dashed line for the overall margin so I can see which months sit above or below it.
- **Total Sales by Sales Method** as a donut, with a small table next to it showing sales, share and margin per method.
- **Total Sales by Region** as bars.
- **Slicers:** Retailer and Year. A side menu jumps to Home, Retail and the hidden Why page.

### 3. Retailer & Product Analysis
![Retail](Retail.png)

- **Total Sales and Operating Margin % by Retailer:** columns for sales and a line for margin.
- **Operating Margin % by Product** and **Total Sales by Product.**
- **Bubble chart:** sales on one axis, margin on the other, bubble size is units sold, with the overall margin as a reference line.
- **Slicers:** Product and Sales Method.

### 4. Why (hidden page)
![Why](Why.png)

The page is hidden from the tabs. It is for someone who sees a number and asks "why is this so?". They click the "?" button in the side menu and land here, and a Back button takes them to the page they came from.

- **Operating Margin % by Retailer,** ranked, with the top retailer highlighted.
- **Decomposition tree** of Operating Profit (332.1M), split by Region, then State, then Retailer.
- Three KPI cards: Total Sales, Operating Margin %, Units Sold.

---

## What I Found

**Sales and profit**
- 899.9M in sales and 332.1M in operating profit, a 36.9% margin, on 2.48M units.

**Retailers**
- West Gear (243.0M, 27% of sales) and Foot Locker (220.1M, 24%) bring in about half of all sales. With Sports Direct (182.5M) the top three make up about 72%.
- The biggest retailer is not the most profitable one. **Sports Direct has the best margin, 40.7%, but only the third-highest sales.** West Gear is the largest retailer with a 35.3% margin, and Walmart is last on both sales (74.6M) and margin (34.6%).

**Sales methods**

| Method | Sales | Share | Margin | Units |
|--------|-------|-------|--------|-------|
| In-store | 356.6M | 40% | 35.8% | 690K |
| Outlet | 295.6M | 33% | 36.5% | 850K |
| Online | 247.7M | 28% | 39.0% | 939K |

- In-store makes the most money in total but has the lowest margin. Online has the smallest sales, but the most units and the best margin (39.0%). In-store units are also worth more: about 517 of sales per unit, against about 264 online.

**Products**
- Men's Street Footwear leads on both sales (209M) and margin (39.7%). Women's Apparel is second on both (179M, 38.3%).
- Men's Athletic Footwear has the weakest margin (33.7%) even though it is the third-biggest product by sales (153.7M).

**Regions and states** (this is the part the Why page shows)
- By sales: West 269.9M, Northeast 186.3M, Southeast 163.2M, South 144.7M, Midwest 135.8M.
- By operating profit: West 89.6M, Northeast 68.0M, South 61.1M, Southeast 60.6M, Midwest 52.8M. The ranking changes: the South sells less than the Southeast but earns more profit.
- The West sells the most (30% of sales) but has the **lowest** margin, 33.2%. The South has the **highest**, 42.3%.
- Inside the West, California earns the most profit (19.3M), but its margin is only 32.1%. New York is the top state by sales (64.2M).

---

## Design and Technical Notes

- **Dark theme** with one blue accent, and a cover page built to look like a brand page.
- **Navigation:** a side menu with page buttons, plus a "?" button that opens the hidden Why page and a Back button on it.
- **Conditional colors with RANKX:** the `Retailer Rank` measure drives the bar colors, so the top retailer is highlighted by itself when the slicers change.
- **Decomposition tree** for Region > State > Retailer.
- **Combo chart clean-up:** the secondary axis of the margin line left small tick marks on the right side of the chart after I hid its labels. Turning the axis off moved the line, so I kept the axis and covered the marks with a small rectangle in the background color.
- **Calendar table** with a date relationship, so the year slicer, monthly charts and prior-year measures work from one date column.

---

## Limits

- Data covers only Adidas US sales in 2020 and 2021, with uneven coverage between the two years (see above), so I do not read the year-over-year change as growth.
- Margins are from the data as given. I did not have cost details, so I can say where margin is high or low, but not why it is.

---

## Tools and Skills

- **Power BI Desktop:** data model, report design, page navigation, hidden pages, bubble and decomposition tree visuals
- **DAX:** measures, `RANKX`, `ALLSELECTED`, `DIVIDE`, time intelligence
- **Data checking:** nulls, duplicates, and reconciling columns against each other
- **Dashboard design:** KPI cards, slicers, dark theme, drill-down

---

## Files in this folder

| File | Description |
|------|-------------|
| `Adidas Sales.pbix` | The Power BI report |
| `Home.png`, `Sales.png`, `Retail.png`, `Why.png` | Dashboard page screenshots |
| `Walkthrough.mp4` | Silent walkthrough video of the dashboard |

## 👤 Author

**Ahmed Sherif** – Junior Data Analyst, Cairo
🌐 [Portfolio](https://portfolio-ten-dun-3thjhixm23.vercel.app) | 🔗 [LinkedIn](https://www.linkedin.com/in/ahmed-sherif-2465382a6) | 💻 [GitHub](https://github.com/a7medsherif)
