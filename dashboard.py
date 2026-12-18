import pandas as pd, plotly.express as px

b = pd.read_csv("clean_batches.csv")
d = pd.read_csv("clean_downtime_long.csv")

def by(col):
    g = b.groupby(col).agg(Batches=("Batch", "count"), Std=("Min batch time", "sum"),
                           Actual=("Actual Duration", "sum"), Avg_Actual=("Actual Duration", "mean"),
                           Avg_Min=("Min batch time", "mean"), Avg_Excess=("Excess", "mean"),
                           Downtime=("Recorded Downtime", "sum")).reset_index()
    g["Efficiency %"] = g["Std"] / g["Actual"] * 100
    return g

ops, prods = by("Operator"), by("Product")
f = d.groupby("Description")["Minutes"].sum().reset_index().sort_values("Minutes", ascending=False)
f["Share %"] = f["Minutes"] / f["Minutes"].sum() * 100
dn = d[d["Minutes"] > 0]
oe = dn[dn["Operator Error"] == "Yes"]
daily = b.groupby("Date")[["Actual Duration", "Min batch time"]].sum().reset_index()

pages = {
 "Production Overview": [px.bar(daily, x="Date", y=["Actual Duration", "Min batch time"], barmode="group",
                                title="Actual vs standard production time by day (min)")],
 "Downtime Analysis": [px.bar(f, x="Minutes", y="Description", orientation="h", title="Downtime minutes by factor"),
                       px.bar(f, x="Description", y="Share %", title="Contribution to total downtime (%)"),
                       px.bar(dn, x="Product", y="Minutes", color="Description", title="Downtime by product and factor")],
 "Operator Performance": [px.bar(ops, x="Operator", y="Batches", title="Batches handled"),
                          px.bar(ops, x="Operator", y="Efficiency %", title="Production efficiency by operator (%)"),
                          px.bar(ops, x="Operator", y="Avg_Excess", title="Average excess time (min)"),
                          px.bar(oe, x="Operator", y="Minutes", color="Description", title="Operator-related downtime by category")],
 "Product Performance": [px.bar(prods, x="Product", y="Batches", title="Production volume (batches)"),
                         px.bar(prods, x="Product", y=["Avg_Actual", "Avg_Min"], barmode="group", title="Actual vs minimum time (avg min)"),
                         px.bar(prods, x="Product", y="Efficiency %", title="Efficiency by product (%)"),
                         px.bar(prods, x="Product", y="Downtime", title="Total recorded downtime (min)")],
}

kpis = {"Total batches": len(b), "Total actual (min)": f"{b['Actual Duration'].sum():,.0f}",
        "Total standard (min)": f"{b['Min batch time'].sum():,.0f}",
        "Production efficiency": f"{b['Min batch time'].sum() / b['Actual Duration'].sum() * 100:.1f}%",
        "Recorded downtime (min)": f"{d['Minutes'].sum():,.0f}"}

html = ["<html><head><meta charset='utf-8'><title>Manufacturing Line Dashboard</title>",
        "<style>body{font-family:Arial;margin:30px} .k{display:inline-block;border:1px solid #ccc;border-radius:8px;"
        "padding:12px 20px;margin:6px;text-align:center} .k b{font-size:24px;display:block}"
        "section{margin-bottom:60px} .g{display:flex;flex-wrap:wrap} .g>div{width:48%}</style></head><body>",
        "<h1>Manufacturing Line Productivity Dashboard</h1>",
        "<p>Small dataset (38 batches, 29 Aug - 3 Sep 2024): findings are indicative, not conclusive.</p>"]
html.append("<p>" + " | ".join(f"<a href='#{i}'>{n}</a>" for i, n in enumerate(pages)) + "</p>")
first = True
for i, (name, figs) in enumerate(pages.items()):
    html.append(f"<section id='{i}'><h2>Page {i+1}: {name}</h2>")
    if i == 0:
        html.append("".join(f"<div class='k'>{k}<b>{v}</b></div>" for k, v in kpis.items()))
    html.append("<div class='g'>")
    for fig in figs:
        html.append("<div>" + fig.to_html(full_html=False, include_plotlyjs="cdn" if first else False) + "</div>")
        first = False
    html.append("</div></section>")
html.append("</body></html>")
open("dashboard.html", "w").write("\n".join(html))
print("Saved dashboard.html")