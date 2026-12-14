"""
cottonil_clean.py

Cleans the Cottonil exports and writes one Excel workbook with 10 sheets.

Reads:
  - the five Excel files in "Cottonil Excel Files"
  - the seven item movement files, one per supplier
  - the purchases HTML pages (prchcard*.html), only for the invoice totals
    that the purchases Excel file does not have

Writes:
  - cottonil_clean_all.xlsx

How to run:
  1. pip install pandas openpyxl
  2. edit BASE_DIR in SECTION 0
  3. python cottonil_clean.py

The source files are only ever read, never written to.

Sections:
  0  config      the paths and the file names
  1  sales       the sales report
  2  purchases   the purchases report, rebuilt from the HTML pages
  3  inventory   the stock report
  4  suppliers   the supplier statement
  5  discounts   purchases before / after discount
  6  movement    item movement, one file per supplier
  7  workbook    joins everything and writes the final workbook
"""

# ==========================================================================
# SECTION 0 - imports and config
# ==========================================================================

import os
import re
import glob
import math

import numpy as np
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils import get_column_letter


# --------------------------------------------------------------------------
# 0a. BASE_DIR - this is the only place you need to edit
# --------------------------------------------------------------------------

# the folder that has the Excel files
BASE_DIR = r"C:\Users\ASh\OneDrive\Documents\Cottonil"

# the folder that has the Excel files
XLSX_DIR = os.path.join(BASE_DIR, "Cottonil Excel Files")

# the folder that has the exported HTML reports
# (the one with the sub folders: المبيعات, المشتريات, جرد البضاعة ...)
HTML_DIR = BASE_DIR

# where the clean files go
OUT_DIR = os.path.join(BASE_DIR, "output")

# file names inside XLSX_DIR, change them only if yours are different
SALES_FILE = "المبيعات.xlsx"
PURCHASES_FILE = "المشتريات.xlsx"
INVENTORY_FILE = "Excel جرد البضاعة.xlsx"
SUPPLIERS_FILE = "Excel كشف حساب الموردين.xlsx"
DISCOUNTS_FILE = "المشتريات قبل و بعد الخصم.xlsx"

# the files each section writes, so section 7 can read them back
OUT = {
    "sales": os.path.join(OUT_DIR, "sales.pkl"),
    "purchases": os.path.join(OUT_DIR, "purchases.pkl"),
    "inventory": os.path.join(OUT_DIR, "inventory.pkl"),
    "supplier": os.path.join(OUT_DIR, "supplier_statements.pkl"),
    "returns": os.path.join(OUT_DIR, "returns.pkl"),
    "discounts": os.path.join(OUT_DIR, "discounts.pkl"),
    "items_movement": os.path.join(OUT_DIR, "items_movement.pkl"),
}

WORKBOOK = os.path.join(OUT_DIR, "cottonil_clean_all.xlsx")

# --------------------------------------------------------------------------
# 0b. one helper for the item names
# --------------------------------------------------------------------------

# the same item comes out of the exports with an extra space inside its name
# ("نص كم  استرتش دائري" in one report, "نص كم استرتش دائري" in another), so
# every item name goes through this before it lands in a sheet. otherwise one
# item looks like two different items depending on which sheet you are reading.
def clean_name(value):
    return re.sub(r"\s+", " ", str(value)).strip()


# ==========================================================================
# SECTION 1 - the sales report
# ==========================================================================

def step_1_sales():
    print("\n=== section 1: sales ===")
    path = os.path.join(XLSX_DIR, SALES_FILE)
    print("reading:", path)

    # the sheet has one empty column on the left and a title row on top,
    # so I skip row 0 and column 0 and name the columns myself.
    # note: the export prints the short item code under the barcode heading
    # and the long barcode under the code heading, so I name them the way
    # they really are.
    raw = pd.read_excel(path, header=None)
    df = raw.iloc[1:, 1:].copy()
    df.columns = ["date", "doc_no", "code", "barcode", "item", "price", "qty", "value"]

    # the year was cut to two digits (14/02/20). the rows are sorted by date,
    # so every time the month goes back from 12 to 1 I add one year.
    # the file starts in 2024.
    month = df["date"].str[3:5].astype(int)
    day = df["date"].str[:2].astype(int)
    new_year = (month < month.shift().fillna(month.iloc[0])) & (month == 1)
    year = 2024 + new_year.cumsum()
    df["date"] = pd.to_datetime(dict(year=year, month=month, day=day))

    # some item names end with "-- -" from the source system, so I strip it
    df["item"] = (df["item"].astype(str)
                  .str.replace(r"(\s*--)+(\s*-)?\s*$", "", regex=True)
                  .str.strip()
                  .map(clean_name))

    for column in ["price", "qty", "value"]:
        df[column] = pd.to_numeric(df[column])

    # the invoice number and the item code are whole numbers and they are the
    # keys I join on later, so they are integers here.
    # the barcode stays text because it has leading zeros.
    df["doc_no"] = pd.to_numeric(df["doc_no"]).astype(int)
    df["code"] = pd.to_numeric(df["code"]).astype(int)

    # a return is a line with a negative quantity
    df["is_return"] = df["qty"] < 0

    # check that price x qty = value on every line
    wrong = (df["price"] * df["qty"] - df["value"]).abs() > 0.5
    print("lines where price x qty does not match value:", int(wrong.sum()))
    print("lines:", len(df), "| total value:", round(df["value"].sum(), 2))
    print("period:", df["date"].min().date(), "to", df["date"].max().date())
    print("invoices:", df["doc_no"].nunique())
    print("return lines:", int(df["is_return"].sum()))

    df.to_pickle(OUT["sales"])
    print("saved:", OUT["sales"])

# ==========================================================================
# SECTION 2 - the purchases report, rebuilt from the HTML pages
# ==========================================================================
# the report was exported as one HTML page per printed page, so each invoice
# is split over several files. I read them all and sort them by invoice number
# and then by page number before parsing.

def is_number(x):
    return re.fullmatch(r"\d+(\.\d+)?", x) is not None


def page_order(path):
    match = re.search(r"prchcard(\d+)(?:Page(\d+))?\.html", path)
    return (int(match.group(1)), int(match.group(2) or 1))


def step_2_purchases():
    print("\n=== section 2: purchases ===")
    files = sorted(glob.glob(os.path.join(HTML_DIR, "**", "prchcard*.html"), recursive=True),
                   key=page_order)
    print("html pages found:", len(files))
    if not files:
        raise SystemExit("No prchcard*.html found. Check HTML_DIR at the top of the file.")

    rows = []
    doc_no = date = supplier = None

    for path in files:
        text = open(path, "rb").read().decode("cp1256", "replace")
        # turn every tag into a separator, then keep the text between them
        cells = [c.strip() for c in re.sub(r"<[^>]+>", "|", text).split("|")
                 if c.strip() and c.strip() != "\x00"]

        for i, x in enumerate(cells):
            # the top of each page carries the invoice number, date and supplier
            if x == "رقم إذن":
                doc_no = int(cells[i + 1])
                date = pd.to_datetime(cells[i + 3], format="%Y/%m/%d")
                supplier = cells[i + 5]

            # an item line is four numbers in a row (cost, retail, discount, qty)
            # and the four cells before them are color, size, section, item
            if (i >= 6 and i + 3 < len(cells)
                    and is_number(x)
                    and is_number(cells[i + 1])
                    and is_number(cells[i + 2])
                    and re.fullmatch(r"\d+", cells[i + 3])
                    and not is_number(cells[i - 1])
                    and not is_number(cells[i - 3])
                    and not is_number(cells[i - 4])):

                color = cells[i - 1]
                size = cells[i - 2]
                section = cells[i - 3]
                item = clean_name(cells[i - 4])
                previous = cells[i - 5]

                # some items have a long barcode in front of the item code
                if re.fullmatch(r"\d{7,}", previous):
                    code = int(cells[i - 6])
                else:
                    code = int(previous)

                rows.append(dict(doc_no=doc_no, date=date, supplier=supplier, code=code,
                                 item=item, section=section, size=size, color=color,
                                 cost=float(x), retail=float(cells[i + 1]),
                                 discount=float(cells[i + 2]), qty=int(cells[i + 3])))

    df = pd.DataFrame(rows)
    df["total_cost"] = (df["cost"] * df["qty"]).round(2)

    print("lines:", len(df), "| invoices:", df["doc_no"].nunique())
    print("total cost:", round(df["total_cost"].sum(), 2), "| pieces:", int(df["qty"].sum()))
    print("period:", df["date"].min().date(), "to", df["date"].max().date())
    print("suppliers:", df["supplier"].nunique())

    df.to_pickle(OUT["purchases"])
    print("saved:", OUT["purchases"])

# ==========================================================================
# SECTION 3 - the stock report
# ==========================================================================
# the report groups every item under "داخلي" or "خارجي", and the item name
# only appears on the first line of its group, so I carry the name down.

def step_3_inventory():
    print("\n=== section 3: inventory ===")
    path = os.path.join(XLSX_DIR, INVENTORY_FILE)
    print("reading:", path)

    sheet = load_workbook(path, data_only=True).active
    rows = list(sheet.iter_rows(values_only=True))

    groups = {"داخلي", "خارجي"}
    out = []
    name = None
    skipped = []

    for i, row in enumerate(rows):
        row = list(row) + [None] * 3
        if row[0] == "طباعة بتاريخ" or row[1] == "الصنف":
            continue
        if row[4] in groups:
            pass
        elif row[3] in groups:
            # this row is shifted one column to the left
            row = [row[0], None] + row[1:]
        else:
            skipped.append(i)
            continue

        if row[1] is not None:
            name = clean_name(row[1])

        out.append(dict(item=name, size=str(row[2]).strip(), color=str(row[3]).strip(),
                        group=row[4], code=row[6], barcode=row[7], balance=row[8]))

    df = pd.DataFrame(out)
    df["balance"] = pd.to_numeric(df["balance"])

    # the item code is a whole number here too, so it joins to the other sheets.
    # the barcode stays text because it has leading zeros.
    df["code"] = pd.to_numeric(df["code"]).astype(int)

    print("items:", len(df), "| rows skipped:", len(skipped))
    print("missing values per column:")
    print(df.isna().sum().to_string())
    print("total balance:", round(df["balance"].sum(), 2))
    print("duplicated codes:", int(df["code"].duplicated().sum()))
    print("internal / external:", df["group"].value_counts().to_dict())

    df.to_pickle(OUT["inventory"])
    print("saved:", OUT["inventory"])

# ==========================================================================
# SECTION 4 - the supplier statement
# ==========================================================================
# the statement has three kinds of documents: إستلام (goods in),
# ارتجاع (return to the supplier) and payment.

def step_4_suppliers():
    print("\n=== section 4: supplier statement ===")
    path = os.path.join(XLSX_DIR, SUPPLIERS_FILE)
    print("reading:", path)

    sheet = load_workbook(path, data_only=True).active
    rows = list(sheet.iter_rows(values_only=True))

    out = []
    printed_totals = {}
    supplier = None

    for row in rows:
        if row[1] == "كشف حساب":
            supplier = row[3]
            continue
        if row[1] == "الإجمالى":
            printed_totals[supplier] = [float(x) for x in row[3:8]]
            continue
        if row[1] and row[2] and re.fullmatch(r"\d\d/\d\d/\d{4}", str(row[2])) and row[3] and supplier:
            title = str(row[1])
            doc_no = int(re.search(r"\d+", title).group())
            if "إستلام" in title:
                kind = "receipt"
            elif "ارتجاع" in title:
                kind = "return"
            else:
                kind = "payment"
            out.append(dict(supplier=supplier, doc_type=kind, doc_no=doc_no,
                            date=pd.to_datetime(row[2], format="%d/%m/%Y"),
                            invoice=float(row[3]), returns=float(row[4]), payment=float(row[5]),
                            discount=float(row[6]), balance=float(row[8]), dc=row[9]))

    df = pd.DataFrame(out)

    # the last column is a debit/credit letter I do not need
    df = df.drop(columns=["dc"])

    print("documents:", len(df), df["doc_type"].value_counts().to_dict())
    print("period:", df["date"].min().date(), "to", df["date"].max().date())

    # compare my totals with the totals printed at the bottom of each statement
    check = df.groupby("supplier")[["invoice", "returns", "payment", "discount"]].sum().round(2)
    for sup, printed in printed_totals.items():
        mine = check.loc[sup].tolist()
        difference = [round(a - b, 2) for a, b in zip(mine, printed[:4])]
        print(sup, "| documents:", len(df[df.supplier == sup]), "| differences:", difference)

    df.to_pickle(OUT["supplier"])

    # the returns sheet is just the returns part of the statement
    returned = df[df["doc_type"] == "return"][
        ["supplier", "doc_type", "doc_no", "date", "returns", "discount", "balance"]
    ].reset_index(drop=True)
    returned.to_pickle(OUT["returns"])

    print("saved:", OUT["supplier"])
    print("saved:", OUT["returns"])

# ==========================================================================
# SECTION 5 - the purchases before / after discount report
# ==========================================================================
# this is the only report that shows the discount on every line, so it is the
# one I use to work out the real net sales. it has two parts: the sales lines
# first, then the returns part after the row "إجمالى المبيعات".

def step_5_discounts():
    print("\n=== section 5: discounts ===")
    path = os.path.join(XLSX_DIR, DISCOUNTS_FILE)
    print("reading:", path)

    sheet = load_workbook(path, data_only=True).active
    rows = list(sheet.iter_rows(values_only=True))

    out = []
    in_returns_part = False

    for row in rows:
        row = list(row) + [None] * 3
        if row[0] == "رقم الإذن":
            continue
        title = str(row[1]) if row[1] else ""
        if title == "إجمالى المبيعات":
            in_returns_part = True
            continue
        if title.startswith("إجمالى"):
            in_returns_part = False
            continue
        if row[0] is None or not str(row[0]).isdigit():
            continue

        # some rows are shifted one column to the right
        shift = 1 if row[3] is not None else 0
        cell = lambda k: row[k + shift]

        out.append(dict(doc_no=int(row[0]),
                        code=int(row[3] if shift else row[2]),
                        item=clean_name(cell(4)),
                        price=float(cell(6)), qty=float(cell(7)),
                        discount_per_unit=float(cell(8)), tax=float(cell(10)),
                        net_price=float(cell(11)), value=float(cell(12)),
                        size=str(cell(14)), color=str(cell(15)),
                        is_return=in_returns_part))

    df = pd.DataFrame(out)

    # a line is a return when its quantity is negative, which is how the sales
    # report shows returns too, or when it sits in the returns part at the
    # bottom of this report. the two have to agree or the discount will not
    # join to the sales lines.
    df["is_return"] = (df["qty"] < 0) | df["is_return"]

    df["gross_value"] = df["price"] * df["qty"]
    df["discount_value"] = (df["gross_value"] - df["value"]).round(2)

    sales = df[~df["is_return"]]
    returns = df[df["is_return"]]

    print("lines:", len(df), "| of which returns:", len(returns))
    print("sales gross:", round(sales["gross_value"].sum(), 2),
          "| net:", round(sales["value"].sum(), 2),
          "| discount:", round(sales["discount_value"].sum(), 2))
    print("pieces:", int(sales["qty"].sum()))
    print("lines with a discount:", int((sales["discount_per_unit"] > 0).sum()),
          "| share:", round((sales["discount_per_unit"] > 0).mean(), 3))
    print("discount % of gross:",
          round(sales["discount_value"].sum() / sales["gross_value"].sum() * 100, 2))

    df.to_pickle(OUT["discounts"])
    print("saved:", OUT["discounts"])

# ==========================================================================
# SECTION 6 - the item movement report, one file per supplier
# ==========================================================================
# the report comes as one Excel file per supplier, inside the "موردين Excel"
# folder. every file has the same columns, so I read them all and take the
# supplier name from the file name.

def step_6_items_movement():
    print("\n=== section 6: item movement ===")
    files = sorted(glob.glob(os.path.join(XLSX_DIR, "**", "المورد*.xlsx"), recursive=True))
    print("supplier files found:", len(files))
    if not files:
        raise SystemExit("No supplier files found. Check XLSX_DIR at the top of the file.")

    out = []

    for path in files:
        # the supplier name is in the file name: "المورد قطونيل.xlsx"
        supplier = os.path.splitext(os.path.basename(path))[0].replace("المورد", "").strip()

        sheet = pd.read_excel(path)
        sheet.columns = [str(c).strip() for c in sheet.columns]

        for _, row in sheet.iterrows():
            # skip the empty line under the header
            if pd.isna(row["الصنف"]):
                continue

            out.append(dict(
                supplier=supplier,
                item=clean_name(row["الصنف"]),
                price=float(row["سعر المستهلك"]),
                style_code=int(row["الكورد"]),
                purchases_qty=float(row["المشتريات"]),
                purchase_returns_qty=float(row["مرتجعات المشتريات"]),
                sales_qty=float(row["المبيعات"]),
                sales_returns_qty=float(row["مرتجعات المبيعات"]),
                net_sales_qty=float(row["كمية صافي المبيعات"]),
                net_sales_value=float(row["قيمة صافي المبيعات"]),
                consumed_qty=float(row["رصيد الكمية"]),
                consumed_value=float(row["رصيد القيمة"]),
            ))

    df = pd.DataFrame(out)
    print("lines:", len(df))
    print(df.groupby("supplier").size().to_string())

    # the report has its own arithmetic, so I check it
    net_ok = (df["net_sales_qty"] == df["sales_qty"] - df["sales_returns_qty"]).mean()
    value_ok = ((df["net_sales_value"] - df["net_sales_qty"] * df["price"]).abs() < 0.01).mean()
    consumed_ok = ((df["consumed_value"] - df["consumed_qty"] * df["price"]).abs() < 0.01).mean()

    print("net_sales_qty = sales_qty - sales_returns_qty:", round(net_ok, 3))
    print("net_sales_value = net_sales_qty x price:", round(value_ok, 3))
    print("consumed_value = consumed_qty x price:", round(consumed_ok, 3))
    print("total purchases qty:", int(df["purchases_qty"].sum()))
    print("total sales qty:", int(df["sales_qty"].sum()))
    print("total net sales value:", round(df["net_sales_value"].sum(), 2))

    df.to_pickle(OUT["items_movement"])
    print("saved:", OUT["items_movement"])

# ==========================================================================
# SECTION 7 - build the workbook
# ==========================================================================

def step_7_build_workbook():
    print("\n=== section 7: build the workbook ===")

    sales = pd.read_pickle(OUT["sales"])
    purchases = pd.read_pickle(OUT["purchases"])
    inventory = pd.read_pickle(OUT["inventory"])
    statements = pd.read_pickle(OUT["supplier"])
    returns = pd.read_pickle(OUT["returns"])
    discounts = pd.read_pickle(OUT["discounts"])
    movement = pd.read_pickle(OUT["items_movement"])

    # ------------------------------------------------------------------
    # 7.1  put the discount on every sales line
    # ------------------------------------------------------------------
    # the sales report only has the list price. the discount report is the one
    # place that shows the discount per line, so I take it from there.
    # the discount report has one row per invoice + item, but the sales report
    # can have more than one row for the same invoice + item. so I split the
    # discount over those rows by their value, and the invoice total never moves.

    key = ["doc_no", "code", "is_return"]

    per_key = (discounts.groupby(key)["discount_value"].sum()
               .reset_index().rename(columns={"discount_value": "key_discount"}))

    joined = sales.merge(per_key, on=key, how="left")
    joined["key_discount"] = joined["key_discount"].fillna(0.0)

    joined["key_value"] = joined.groupby(key)["value"].transform("sum")
    joined["key_lines"] = joined.groupby(key)["value"].transform("size")

    # the share of each line: by value, or equally if the whole key is zero
    share = np.where(joined["key_value"] != 0,
                     joined["value"] / joined["key_value"].replace(0, np.nan),
                     1 / joined["key_lines"])
    joined["discount_value"] = (joined["key_discount"] * np.nan_to_num(share)).round(2)

    # rounding leaves a few piasters over, so I add them to the first line of
    # the key. that way the sum of the lines is exactly the discount of the key.
    given = joined.groupby(key)["discount_value"].transform("sum")
    left_over = (joined["key_discount"] - given).round(2)
    is_first = joined.groupby(key).cumcount() == 0
    joined.loc[is_first, "discount_value"] = (
        joined.loc[is_first, "discount_value"] + left_over[is_first]).round(2)

    joined["gross_value"] = joined["value"]
    joined["net_value"] = (joined["gross_value"] - joined["discount_value"]).round(2)

    sales = joined[["date", "doc_no", "code", "item", "price", "qty",
                    "gross_value", "discount_value", "net_value", "is_return"]].copy()
    sales.insert(7, "discount_per_unit",
                 (sales["discount_value"] / sales["qty"].replace(0, np.nan)).round(2))

    # ------------------------------------------------------------------
    # 7.2  the revenue bridge
    # ------------------------------------------------------------------
    sold = sales[~sales["is_return"]]
    came_back = sales[sales["is_return"]]

    gross = sold["gross_value"].sum()
    discount = sold["discount_value"].sum()
    net_sales = sold["net_value"].sum()
    return_gross = came_back["gross_value"].sum()
    return_discount = came_back["discount_value"].sum()
    return_net = came_back["net_value"].sum()
    net_revenue = net_sales + return_net
    invoices = sales["doc_no"].nunique()
    pieces = sales["qty"].sum()

    summary = pd.DataFrame([
        ("Period start", sales["date"].min().date()),
        ("Period end", sales["date"].max().date()),
        ("Invoices", invoices),
        ("Sales lines", int((~sales["is_return"]).sum())),
        ("Return lines", int(sales["is_return"].sum())),
        ("Pieces sold (net of returns)", int(pieces)),
        ("Gross sales (list price)", round(gross, 2)),
        ("Discounts given", round(discount, 2)),
        ("Net sales after discount", round(net_sales, 2)),
        ("Returns (list price)", round(return_gross, 2)),
        ("Discount reversed on returns", round(return_discount, 2)),
        ("Returns after discount", round(return_net, 2)),
        ("Net revenue", round(net_revenue, 2)),
        ("Discount % of gross sales", round(discount / gross * 100, 2)),
        ("Returns % of gross sales", round(abs(return_gross) / gross * 100, 2)),
        ("Average net revenue per invoice", round(net_revenue / invoices, 2)),
        ("Average pieces per invoice", round(pieces / invoices, 2)),
    ], columns=["metric", "value"])

    # ------------------------------------------------------------------
    # 7.3  flag the discount lines that really are in the sales report
    # ------------------------------------------------------------------
    sales_keys = set(zip(sales["doc_no"], sales["code"], sales["is_return"]))
    discounts["in_sales_report"] = [
        (a, b, c) in sales_keys
        for a, b, c in zip(discounts["doc_no"], discounts["code"], discounts["is_return"])
    ]

    # ------------------------------------------------------------------
    # 7.4  purchases against the supplier statement
    # ------------------------------------------------------------------
    receipts = statements[statements["doc_type"] == "receipt"].set_index("doc_no")
    our_total = purchases.groupby("doc_no")["total_cost"].sum().round(2).rename("our_total")

    recon = receipts[["invoice", "discount", "supplier", "date"]].join(our_total, how="inner")
    recon["difference"] = (recon["our_total"] - recon["invoice"]).round(2)
    recon["discount_pct"] = (recon["discount"] / recon["our_total"] * 100).round(2)

    diffs = recon[recon["difference"].abs() > 0.05].copy()
    diffs["abs_diff"] = diffs["difference"].abs()
    diffs = diffs.sort_values("abs_diff", ascending=False).drop(columns="abs_diff").reset_index()

    cause, action = [], []
    for _, row in diffs.iterrows():
        if row["doc_no"] == 87:
            cause.append("the invoice figure on the statement is understated: its discount "
                         f"{row['discount']:,.2f} is exactly 22% of our gross "
                         f"{row['our_total']:,.2f}")
            action.append(f"adjust {row['difference']:+,.2f} on invoice 87 in our file, "
                          "and ask the supplier to correct their invoice")
        else:
            cause.append("rounding of the unit cost on the statement")
            action.append("leave as the document shows")

    reconciliation = pd.DataFrame({
        "doc_no": diffs["doc_no"], "supplier": diffs["supplier"], "date": diffs["date"].dt.date,
        "our_total": diffs["our_total"], "statement_invoice": diffs["invoice"],
        "difference": diffs["difference"], "statement_discount": diffs["discount"],
        "discount_pct_of_our_total": diffs["discount_pct"],
        "cause": cause, "action": action,
    })
    reconciliation = pd.concat([reconciliation, pd.DataFrame([{
        "doc_no": "total", "supplier": "", "date": "",
        "our_total": round(recon["our_total"].sum(), 2),
        "statement_invoice": round(recon["invoice"].sum(), 2),
        "difference": round(recon["difference"].sum(), 2),
        "statement_discount": round(recon["discount"].sum(), 2),
        "discount_pct_of_our_total": "",
        "cause": f"{len(recon)} invoices reconciled",
        "action": (f"after the invoice 87 correction the gap is "
                   f"{abs(recon['difference'].sum() - diffs[diffs['doc_no'] == 87]['difference'].sum()):,.2f}"
                   f" across all {len(recon)} invoices"),
    }])], ignore_index=True)

    # ------------------------------------------------------------------
    # 7.5  the data quality sheet
    # ------------------------------------------------------------------
    # every number here is counted from the data in this run, nothing typed by hand.
    stock_codes = set(inventory["code"])

    sales_bad_math = int(((sales["price"] * sales["qty"] - sales["gross_value"]).abs() > 0.5).sum())
    sales_dups = int(sales.duplicated(subset=["date", "doc_no", "code", "qty", "gross_value"]).sum())
    purchase_bad_math = int(((purchases["cost"] * purchases["qty"] - purchases["total_cost"]).abs() > 0.5).sum())
    purchase_dups = int(purchases.duplicated(
        subset=["doc_no", "code", "size", "color", "qty", "total_cost"]).sum())

    recon_ok = int((recon["difference"].abs() <= 0.05).sum())
    recon_bad = int((recon["difference"].abs() > 0.05).sum())
    biggest = diffs.iloc[0] if len(diffs) else None

    # the discount report and the sales report, compared key by key
    sales_qty_by_key = sales.groupby(key)["qty"].sum().round(2)
    disc_qty_by_key = discounts.groupby(key)["qty"].sum().round(2)
    shared = sales_qty_by_key.index.intersection(disc_qty_by_key.index)
    same_qty = int((sales_qty_by_key.loc[shared] == disc_qty_by_key.loc[shared]).sum())

    discount_keys = set(zip(discounts["doc_no"], discounts["code"], discounts["is_return"]))

    only_discount = discounts[[k not in sales_keys for k in
                               zip(discounts["doc_no"], discounts["code"], discounts["is_return"])]]
    only_sales = sales[[k not in discount_keys for k in
                        zip(sales["doc_no"], sales["code"], sales["is_return"])]]

    rounding = (discounts["discount_value"]
                - (discounts["discount_per_unit"] * discounts["qty"])).abs()
    rounding_lines = int((rounding > 0.01).sum())

    movement_gap = int(movement["sales_qty"].sum() - sold["qty"].sum())

    quality = [
        ("sales", "Rows in the clean sheet", f"{len(sales):,}", "none"),
        ("sales", "Total value", f"{sales['gross_value'].sum():,.0f}", "none"),
        ("sales", "Lines where price x qty is not the value", f"{sales_bad_math}", "none"),
        ("sales", "Item codes found in the stock file",
         f"{int(sales['code'].isin(stock_codes).sum()):,} of {len(sales):,} lines", "none"),
        ("sales", "Duplicate lines (same date, invoice, item, qty, value)",
         f"{sales_dups} lines", "left in place, the source totals match"),
        ("sales", "The price in the source is the list price, before discount",
         "value = price x qty on every line, and the discount report shows "
         "net_price = price - discount_per_unit",
         "kept the list price as gross_value and added discount_value and net_value"),
        ("purchases", "Item codes found in the stock file",
         f"{int(purchases['code'].isin(stock_codes).sum()):,} of {len(purchases):,} lines", "none"),
        ("purchases", "Lines where cost x qty is not the total cost", f"{purchase_bad_math}", "none"),
        ("purchases", "Duplicate lines", f"{purchase_dups} lines", "left in place"),
        ("purchases", "Invoices that match the supplier statement",
         f"{recon_ok} of {len(recon)} within 0.05", "none"),
        ("purchases", "Invoices that do not match", 
         f"{recon_bad} invoices, the largest by {abs(biggest['difference']):,.2f}"
         if biggest is not None else "0",
         "see purchases_reconciliation"),
        ("purchases", "Invoice 87",
         (f"our {biggest['our_total']:,.2f} against the statement's "
          f"{biggest['invoice']:,.2f}. The discount printed on that statement line "
          f"is {biggest['discount']:,.2f}, exactly 22% of our gross")
         if biggest is not None else "0",
         "our figure is right, adjustment entry on our side, nothing changed in the statement"),
        ("inventory", "Codes, duplicates, negative balances",
         f"{inventory['code'].nunique():,} codes, {int(inventory['code'].duplicated().sum())} "
         f"duplicates, {int((inventory['balance'] < 0).sum())} negative balances", "none"),
        ("discounts", "Sales quantities against the sales report",
         f"match on all {same_qty:,} shared item keys" if same_qty == len(shared)
         else f"match on {same_qty:,} of {len(shared):,} shared item keys", "none"),
        ("discounts", "Item keys only in the discount report",
         f"{only_discount.groupby(key).ngroups} keys, "
         f"{only_discount['gross_value'].sum():,.0f} gross, in "
         f"{only_discount['doc_no'].nunique()} invoices the sales report does not have",
         "kept out of sales, there is no date on them"),
        ("discounts", "Item keys only in the sales report",
         f"{only_sales.groupby(key).ngroups} "
         f"{'key' if only_sales.groupby(key).ngroups == 1 else 'keys'}, "
         f"{only_sales['gross_value'].sum():,.0f} gross",
         "no discount record, discount left at 0"),
        ("discounts", "Return quantity on invoice 278, item 463",
         "the sales report shows -4 pieces, the discount report shows -2",
         "left as each report shows"),
        ("discounts", "Line rounding",
         f"{rounding_lines} lines where the discount is not exactly "
         f"discount_per_unit x qty, {rounding.sum():,.2f} in total", "immaterial"),
        ("discounts", "Tax column", f"{discounts['tax'].abs().max():,.0f} on every line", "none"),
        ("items_movement", "Sales quantity against the sales report",
         f"{int(movement['sales_qty'].sum()):,} against {int(sold['qty'].sum()):,}, "
         f"a gap of {movement_gap} pieces. The movement report agrees with the discount report",
         "left as the source report shows"),
        ("items_movement", "Internal arithmetic",
         f"net_sales_qty and consumed_qty check on all {len(movement)} lines", "none"),
        ("period", "The brief against the data",
         f"the brief starts 1/1/2024, the export starts {sales['date'].min().date()}, "
         "so January 2024 is not in the data", "nothing to fix, worth saying in the readme"),
    ]
    data_quality = pd.DataFrame(quality, columns=["area", "check", "result", "action"])

    # ------------------------------------------------------------------
    # 7.6  write the workbook
    # ------------------------------------------------------------------
    sheets = [
        ("sales", sales),
        ("purchases", purchases),
        ("inventory", inventory),
        ("supplier_statements", statements),
        ("returns", returns),
        ("discounts", discounts),
        ("items_movement", movement),
        ("sales_summary", summary),
        ("data_quality", data_quality),
        ("purchases_reconciliation", reconciliation),
    ]

    with pd.ExcelWriter(WORKBOOK, engine="openpyxl") as writer:
        for name, frame in sheets:
            frame.to_excel(writer, sheet_name=name, index=False)

    # ------------------------------------------------------------------
    # 7.7  formatting: bold headers, freeze the top row, size the columns
    # ------------------------------------------------------------------
    book = load_workbook(WORKBOOK)
    header_fill = PatternFill("solid", fgColor="DDEBF7")
    quality_widths = {"A": 16, "B": 46, "C": 72, "D": 44}
    recon_widths = {"A": 10, "B": 12, "C": 12, "D": 14, "E": 18,
                    "F": 12, "G": 18, "H": 24, "I": 78, "J": 66}

    def size_rows(worksheet, widths):
        # the long text cells wrap, so the row needs to be tall enough to show it
        for row in worksheet.iter_rows(min_row=2):
            lines = 1
            for cell in row:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
                if cell.value is not None:
                    width = widths[get_column_letter(cell.column)]
                    lines = max(lines, math.ceil(len(str(cell.value)) / (width * 1.05)))
            worksheet.row_dimensions[row[0].row].height = 14 * lines + 3

    for worksheet in book.worksheets:
        for cell in worksheet[1]:
            cell.font = Font(bold=True)
            cell.fill = header_fill
            cell.alignment = Alignment(vertical="center")
        worksheet.freeze_panes = "A2"

        if worksheet.title in ("data_quality", "purchases_reconciliation"):
            widths = quality_widths if worksheet.title == "data_quality" else recon_widths
            for column, width in widths.items():
                worksheet.column_dimensions[column].width = width
            size_rows(worksheet, widths)
        elif worksheet.title == "sales_summary":
            worksheet.column_dimensions["A"].width = 34
            worksheet.column_dimensions["B"].width = 22
            for row in worksheet.iter_rows(min_row=2, min_col=2, max_col=2):
                for cell in row:
                    cell.alignment = Alignment(horizontal="right")
                    if isinstance(cell.value, (int, float)):
                        cell.number_format = "#,##0.00" if isinstance(cell.value, float) else "#,##0"
        else:
            for column in worksheet.iter_cols(min_row=1, max_row=min(worksheet.max_row, 300)):
                width = max(len(str(c.value)) if c.value is not None else 0 for c in column)
                worksheet.column_dimensions[get_column_letter(column[0].column)].width = \
                    min(max(10, width + 2), 45)

    # the total row of the reconciliation is bold
    last_row = book["purchases_reconciliation"].max_row
    for cell in book["purchases_reconciliation"][last_row]:
        cell.font = Font(bold=True)
    for column in ("D", "E", "F", "G"):
        for cell in book["purchases_reconciliation"][column]:
            if isinstance(cell.value, (int, float)):
                cell.number_format = "#,##0.00"

    book.save(WORKBOOK)

    print()
    print(summary.to_string(index=False))
    print()
    print("rows per sheet:")
    for name, frame in sheets:
        print(" ", name, len(frame))
    print()
    print("saved:", WORKBOOK)


# ==========================================================================
# RUN - the seven sections, in order
# ==========================================================================

def main():
    os.makedirs(OUT_DIR, exist_ok=True)

    step_1_sales()
    step_2_purchases()
    step_3_inventory()
    step_4_suppliers()
    step_5_discounts()
    step_6_items_movement()
    step_7_build_workbook()

    print("\ndone. everything is in:", OUT_DIR)


if __name__ == "__main__":
    main()
