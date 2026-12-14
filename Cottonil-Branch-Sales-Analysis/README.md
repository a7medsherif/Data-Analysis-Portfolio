# Cottonil Branch Sales Analysis | Python + Power BI

A 5-page Power BI report on one Cottonil branch, built on 17 months of sales, February 2024 to June 2025. The branch sold EGP 3.20M net on 4,221 invoices and 18,648 pieces.

The data did not arrive as one table. It came as five Excel reports, a folder of HTML page exports and seven item movement files, one per supplier. I cleaned all of it in Python first, then built the report on the clean workbook.

[Walkthrough video](Walkthrough.mp4)

---

## The task

The brief asked for four reports on the branch: sales, items, offers and discounts, and returns. It also asked for the best products and the best suppliers.

I built the four reports as pages of one dashboard on one data model, so a number on the sales page and the same number on the items page come from the same place.

---

## The data

| Report | What it holds |
|--------|---------------|
| Sales | one row per item line on an invoice, 9,193 rows, sales and returns together |
| Purchases | what the branch bought, with cost, 2,939 rows |
| Inventory | stock on hand at the end of the export, 849 item codes |
| Supplier statements | goods in, returns to the supplier and payments, 380 rows |
| Purchases before / after discount | the only report that shows the discount on every line, 9,060 rows |
| Item movement | purchases, sales and consumption per item, one Excel file per supplier, 7 files |

The Excel export does not hold everything, so the HTML export was read too for the fields it lacks: the branch name, the period and the warehouse.

**Period:** 2024-02-14 to 2025-06-30. The brief says January 2024 to June 2025, but the export starts on 14 February, so January is not in the data and February is half a month. I did not read February 2024 as a trend point.

---

## Cleaning it in Python

`cottonil_clean.py` is one script in seven sections, in the order the reports come in: sales, purchases, inventory, suppliers, discounts, movement, then the workbook. It only reads the source files, and it writes one workbook with 10 sheets.

What the cleaning had to handle:

- **Purchases are split over pages.** That report was exported as one HTML page per printed page, so an invoice is spread over several files. The script reads them all, sorts by invoice number and then page number, and puts the lines back together.
- **The stock report repeats nothing.** The item name appears only on the first line of its group, so the script carries it down to the lines under it.
- **The same item is spelled two ways.** One report has an extra space inside the name, the other does not. Every name goes through one small function before it lands in a sheet, otherwise one item looks like two items.
- **Prices in the sales report are list prices.** The discount only shows on the before / after discount report, so net sales are worked out there and joined back by invoice, item and quantity.

---

## Checking the data before I used it

The checks are in the workbook on the `data_quality` sheet, so a number on the dashboard can be traced back.

- price x quantity equals the value on every line, and all 9,193 sales lines have their item code in the stock file.
- **98 duplicate lines** (same date, invoice, item, quantity and value). I left them in. The source totals match with them in, and taking them out would break that match.
- **321 of 333 purchase invoices** agree with the supplier statement to within 0.05. Twelve do not, the largest by 280.80. One of them is explained: invoice 87 shows 9,827.47 against the statement's 9,546.67, and the discount printed on the statement line is 2,162.04, exactly 22% of our gross. Our figure is right and the adjustment sits on our side.
- **The discount report and the sales report** agree on 9,040 of 9,041 item keys. Nineteen keys worth 7,401 exist only in the discount report and carry no date, so they stay out of sales.
- **Item movement against the sales report:** 19,139 pieces against 19,101, a gap of 38 pieces. Each report is left as it shows.
- **149 lines** where the discount is not exactly the per-unit discount times the quantity, 3.49 in total. Small enough to leave.

---

## The model

| Type | Table |
|------|-------|
| Fact | `Sales` (sales and return lines, with a flag for returns) |
| Dimension | `Products` (one row per item code, with the stock balance) |
| Dimension | `Dim_Date` (calendar, related to the sales date) |
| Measures | `_Measures` (an empty table that holds only the DAX measures) |

The measures cover the four KPI groups: Total Net Sales, Invoice Count, Avg Basket and Return Rate; Active SKUs, Top Item Share, Dead Stock Codes and Units Sold; Discount Value, Discount Rate, Discounted Invoices and Avg Discount; Returns Value, Return Invoices and Avg Return. Each card also has a pair of measures for the change against the previous month, one for the number and one for the arrow and its colour.

---

## Dashboard pages

### 1. Home
![Home](home.jpeg)

The cover: the report name, the period, the invoice count, and four cards (sales, items, discounts, returns) that also work as buttons to the four pages.

### 2. Sales Overview
![Sales](sales.jpeg)

- Four KPI cards, each with the change against the previous month: Total Net Sales 3.20M, Invoice Count 4,221, Avg Basket 758.53, Return Rate 3.37%.
- Net sales by month, with invoices per month next to it.
- Net sales by weekday.
- Top 6 items and lowest 6 items by net sales.
- Slicers for group, size and month. The side menu jumps to the other pages.

### 3. Items Overview
![Items](items.jpeg)

- Active SKUs 747, dead stock codes 102, top item share 2.91%, units sold 18,648.
- Top 8 items and lowest 5 items by net sales.
- Stock against sales, one dot per item: how much stock an item carries against what it sold.
- Stock in against stock out by month.
- A table of what is left in stock, with size and pieces.

### 4. Discounts Overview
![Discounts](discounts.jpeg)

- Discount value 61.8K, discount rate 1.89%, 496 discounted invoices, average discount 125.
- Discount value against net sales by month.
- Top discounted items by discount value.
- Net sales at full price against net sales after discount.
- Discount % against units sold, one dot per item.
- A table of the top discounted items with discount value, total sales and discount %.

### 5. Returns Overview
![Returns](returns.jpeg)

- Returns value 113.8K, return rate 3.37%, 171 return invoices, average return 484.
- Returns by month, and return rate by month.
- Most returned items by value.
- Returns by category.

---

## What I found

**Sales**
- EGP 3.20M net over 17 months on 4,221 invoices, an average basket of EGP 758.53.
- November 2024 (EGP 250K) and May 2025 (EGP 263K) were the best months. March to June 2025 came in 16% above the same four months of 2024, EGP 829K against 715K.
- Thursday is the branch's strongest day and Monday its weakest, EGP 523K against 435K across the period.

**Items**
- Socks carry the volume: 3,846 pieces, 21% of everything sold, for EGP 264K.
- The value sits in two summer men's pyjama lines, trousers at EGP 93.3K and shorts at EGP 77.4K. That is 5.3% of net sales from 274 pieces.
- No item carries the branch on its own. The top item is 2.91% of net sales, and it takes 747 items to make the total.
- 4,540 pieces were left in stock. 102 of the 849 item codes in the stock file never sold in the period, and 28 of those still have stock: 123 pieces, mostly kids' sizes with 4 to 6 left.

**Discounts**
- Discounts took EGP 61.8K off the bill. That is 1.89% of the list price of what was sold, spread over 496 of the 4,221 invoices.
- Where a line was discounted it went down 8.7% on average, and most discounted lines sat between 5% and 10%.
- The biggest discount value went to the best seller: EGP 1,754 on the top pyjama line, 1.85% of what that item sold.
- The discount goes to the slow items. Items that sold 100 pieces or more were discounted 1.62% of their price. Items under 20 pieces were discounted 2.45%.

**Returns**
- EGP 113.8K came back, 3.37% of sales, on 171 invoices. The 235 returned lines average EGP 484.
- Returns peak in June 2025 (EGP 15.7K) and November 2024 (EGP 14.4K).
- Winter pyjamas are the most returned items: the men's winter XL came back for EGP 5.8K, the women's winter XXL for 4.1K and the men's winter M for 3.7K.
- Men's items carry the largest part of the returned value, EGP 74K of the 114K.

---

## Limits

- 17 months only, and January 2024 is missing from the export.
- The brief also asked for a sales forecast. This report stops at the four reports.
- Stock is a snapshot at the end of the export, not a monthly balance, so stock against sales compares one point in time.
- The report shows what sold, what was discounted and what came back. It does not show profit: the cost in the purchases report is not linked to the sold items at a level I could trust.
- The 98 duplicate lines and the 38-piece gap between the movement report and the sales report are left as the source shows them.

---

## Tools and skills

- **Python (pandas, openpyxl):** reading five Excel reports, a folder of HTML exports and seven supplier files into one clean workbook
- **Power BI Desktop:** the model, five report pages, page navigation, slicers, scatter and combo charts
- **DAX:** the KPI measures, and the month-over-month change with its arrow and colour
- **Data checking:** totals against the source reports, invoices against supplier statements, the discount report against the sales report

---

## Files in this folder

| File | Description |
|------|-------------|
| [cottonil_clean.py](cottonil_clean.py) | the Python script that cleans the exports |
| `Python-Cleaning-Code.svg` | the purchases parser from `cottonil_clean.py`, as it looks in the editor |
| `home.jpeg`, `sales.jpeg`, `items.jpeg`, `discounts.jpeg`, `returns.jpeg` | dashboard page screenshots |
| `Walkthrough.mp4` | silent walkthrough of the report |

## 👤 Author

**Ahmed Sherif** – Junior Data Analyst, Cairo
🌐 [Portfolio](https://portfolio-ten-dun-3thjhixm23.vercel.app) | 🔗 [LinkedIn](https://www.linkedin.com/in/ahmed-sherif-2465382a6) | 💻 [GitHub](https://github.com/a7medsherif)
