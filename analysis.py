import pandas as pd, numpy as np
from pathlib import Path

# ---------- LOAD ----------
BASE = Path(__file__).parent
FILE = next(BASE.glob("data*/*.xlsx"))
print("Looking for:", FILE, "| exists:", FILE.exists())

prod = pd.read_excel(FILE, sheet_name="Line productivity")
products = pd.read_excel(FILE, sheet_name="Products")
factors = pd.read_excel(FILE, sheet_name="Downtime factors")
down = pd.read_excel(FILE, sheet_name="Line downtime", header=1)   # header=1 skips the title row

# downtime headers: first column = Batch, the rest = factor IDs (ints)
down.columns = ["Batch"] + [int(float(c)) for c in down.columns[1:]]
down["Batch"] = down["Batch"].astype(int)

# strip stray spaces in text columns (the time columns are left alone)
for df in (prod, products, factors):
    for c in df.select_dtypes(include=["object", "string"]).columns:
        if c in ("Start Time", "End Time"):
            continue
        df[c] = df[c].astype(str).str.strip()

# ---------- INTEGRITY CHECKS (use in your report) ----------
print("Shapes:", prod.shape, products.shape, factors.shape, down.shape)
print("Batch unique:", prod["Batch"].is_unique)
print("Products unmatched:", set(prod["Product"]) - set(products["Product"]))
print("Batches only in productivity:", set(prod["Batch"]) - set(down["Batch"]))
print("Batches only in downtime:", set(down["Batch"]) - set(prod["Batch"]))
print("Operators:", sorted(prod["Operator"].unique()), "| Products:", prod["Product"].nunique())
print("Dates:", prod["Date"].min().date(), "to", prod["Date"].max().date())
blanks = int(down.drop(columns="Batch").isna().sum().sum())
print("Blank downtime cells:", blanks, "of", down.drop(columns="Batch").size)
print(products)
print(factors)

# ---------- DURATION (handles midnight) ----------
d = pd.to_datetime(prod["Date"]).dt.strftime("%Y-%m-%d")
start_t = prod["Start Time"].astype(str).str.strip().str[-8:]   # keeps just HH:MM:SS
end_t = prod["End Time"].astype(str).str.strip().str[-8:]

start = pd.to_datetime(d + " " + start_t, format="%Y-%m-%d %H:%M:%S")
end = pd.to_datetime(d + " " + end_t, format="%Y-%m-%d %H:%M:%S")

crossed = end < start
end = end.where(~crossed, end + pd.Timedelta(days=1))
prod["Crossed Midnight"] = crossed
prod["Actual Duration"] = (end - start).dt.total_seconds() / 60
print("\nMidnight crossings:", int(crossed.sum()))
print(prod.loc[crossed, ["Date", "Batch", "Operator", "Start Time", "End Time", "Actual Duration"]])
print(prod["Actual Duration"].describe())

# ---------- JOIN + EXCESS ----------
batches = prod.merge(products, on="Product", how="left", validate="m:1")
batches["Excess"] = batches["Actual Duration"] - batches["Min batch time"]
print(batches[["Batch", "Product", "Operator", "Actual Duration", "Min batch time", "Excess"]].head(10))
print("Negative excess (faster than minimum):", int((batches["Excess"] < 0).sum()))

# ---------- UNPIVOT DOWNTIME ----------
long = down.melt(id_vars="Batch", var_name="Factor", value_name="Minutes")
long["Minutes"] = long["Minutes"].fillna(0)   # ASSUMPTION: blank = no downtime recorded
long = (long.merge(factors, on="Factor", how="left", validate="m:1")
            .merge(batches[["Batch", "Product", "Operator", "Flavor", "Size"]], on="Batch", how="left"))
print("\nLong table:", long.shape, "-> expect 456 rows (38 x 12)")
print("Total recorded downtime (min):", long["Minutes"].sum())

# ---------- TASK 2-5: ANALYSIS ----------
pd.set_option("display.width", 200, "display.max_columns", 20)

def summarise(df, by):
    g = df.groupby(by).agg(Batches=("Batch", "count"),
                           Std=("Min batch time", "sum"),
                           Actual=("Actual Duration", "sum"),
                           Avg_Actual=("Actual Duration", "mean"),
                           Avg_Excess=("Excess", "mean"))
    g["Efficiency %"] = g["Std"] / g["Actual"] * 100      # standard ÷ actual, as the brief requires
    return g

# recorded downtime per batch, and operator-error downtime per batch
batches = batches.merge(long.groupby("Batch")["Minutes"].sum().rename("Recorded Downtime"), on="Batch", how="left")
op_err_long = long[long["Operator Error"] == "Yes"]
batches = batches.merge(op_err_long.groupby("Batch")["Minutes"].sum().rename("OpError Downtime"), on="Batch", how="left")
batches["OpError Downtime"] = batches["OpError Downtime"].fillna(0)
batches["Gap (excess - recorded)"] = batches["Excess"] - batches["Recorded Downtime"]

# Task 2: efficiency
print("\nOVERALL efficiency %:", round(batches["Min batch time"].sum() / batches["Actual Duration"].sum() * 100, 1))
print("Total actual:", batches["Actual Duration"].sum(), "| Total standard:", batches["Min batch time"].sum())
print("\nBy product:\n", summarise(batches, "Product").round(1))
print("\nTop 5 batches by excess:\n",
      batches.nlargest(5, "Excess")[["Batch", "Product", "Operator", "Actual Duration", "Min batch time", "Excess", "Recorded Downtime"]])

# Task 3: downtime
by_factor = (long.groupby("Description")
             .agg(Total_Minutes=("Minutes", "sum"), Occurrences=("Minutes", lambda s: int((s > 0).sum()))))
by_factor["Pct of total"] = by_factor["Total_Minutes"] / by_factor["Total_Minutes"].sum() * 100
by_factor = by_factor.sort_values("Total_Minutes", ascending=False)
print("\nDowntime by factor:\n", by_factor.round(1))
dt_prod = long.pivot_table(index="Product", columns="Description", values="Minutes", aggfunc="sum", fill_value=0)
dt_op = long.pivot_table(index="Operator", columns="Description", values="Minutes", aggfunc="sum", fill_value=0)
print("\nDowntime by product:\n", dt_prod)
print("\nDowntime by operator:\n", dt_op)

# Task 4: operators
ops = summarise(batches, "Operator")
ops["Total Downtime"] = batches.groupby("Operator")["Recorded Downtime"].sum()
ops["OpError Downtime"] = batches.groupby("Operator")["OpError Downtime"].sum()
print("\nOperator summary:\n", ops.round(1))
print("\nProduct mix per operator:\n", pd.crosstab(batches["Operator"], batches["Product"]))
print("\nOperator-error downtime by operator and category:\n",
      op_err_long.pivot_table(index="Operator", columns="Description", values="Minutes", aggfunc="sum", fill_value=0))

# Task 5: products
prod_sum = summarise(batches, ["Product", "Flavor", "Size"])
prod_sum["Total Downtime"] = batches.groupby(["Product", "Flavor", "Size"])["Recorded Downtime"].sum()
print("\nProduct summary:\n", prod_sum.round(1))

# Reconciliation (brief limitation #8)
print("\nExcess vs recorded downtime:\n", batches[["Excess", "Recorded Downtime", "Gap (excess - recorded)"]].describe().round(1))
print("Correlation:", round(batches["Excess"].corr(batches["Recorded Downtime"]), 2))

# ---------- EXPORT (cleaned datasets deliverable) ----------
batches.to_csv("clean_batches.csv", index=False)
long.to_csv("clean_downtime_long.csv", index=False)
by_factor.to_csv("downtime_by_factor.csv")
ops.to_csv("operator_summary.csv")
prod_sum.to_csv("product_summary.csv")
print("\nSaved CSVs.")