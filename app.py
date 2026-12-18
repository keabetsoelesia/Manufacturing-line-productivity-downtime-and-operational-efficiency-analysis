import pandas as pd, plotly.express as px, streamlit as st

st.set_page_config(page_title="Manufacturing Line Dashboard", layout="wide")
b = pd.read_csv("clean_batches.csv", parse_dates=["Date"])
d = pd.read_csv("clean_downtime_long.csv")

# ---- filters (apply to every page) ----
st.sidebar.title("Filters")
ops = st.sidebar.multiselect("Operator", sorted(b["Operator"].unique()), default=sorted(b["Operator"].unique()))
prods = st.sidebar.multiselect("Product", sorted(b["Product"].unique()), default=sorted(b["Product"].unique()))
dmin, dmax = b["Date"].min().date(), b["Date"].max().date()
dr = st.sidebar.date_input("Date range", (dmin, dmax), min_value=dmin, max_value=dmax)
if len(dr) == 2:
    b = b[(b["Date"].dt.date >= dr[0]) & (b["Date"].dt.date <= dr[1])]
b = b[b["Operator"].isin(ops) & b["Product"].isin(prods)]
d = d[d["Batch"].isin(b["Batch"])]
page = st.sidebar.radio("Page", ["Production Overview", "Downtime Analysis", "Operator Performance", "Product Performance"])

def eff(g): return g["Min batch time"].sum() / g["Actual Duration"].sum() * 100
def by(col):
    g = b.groupby(col).apply(lambda x: pd.Series({
        "Batches": len(x), "Avg Actual": x["Actual Duration"].mean(), "Avg Min": x["Min batch time"].mean(),
        "Avg Excess": x["Excess"].mean(), "Efficiency %": eff(x),
        "Total Downtime": x["Recorded Downtime"].sum(), "OpError Downtime": x["OpError Downtime"].sum()})).reset_index()
    return g

st.title(page)
st.caption("Small dataset (38 batches, 29 Aug - 3 Sep 2024): findings are indicative, not conclusive.")

if b.empty:
    st.warning("No batches match the filters."); st.stop()

if page == "Production Overview":
    c = st.columns(5)
    c[0].metric("Total batches", len(b))
    c[1].metric("Total actual (min)", f"{b['Actual Duration'].sum():,.0f}")
    c[2].metric("Total standard (min)", f"{b['Min batch time'].sum():,.0f}")
    c[3].metric("Production efficiency", f"{eff(b):.1f}%")
    c[4].metric("Recorded downtime (min)", f"{d['Minutes'].sum():,.0f}")
    daily = b.groupby(b["Date"].dt.date)[["Actual Duration", "Min batch time"]].sum().reset_index()
    st.plotly_chart(px.bar(daily, x="Date", y=["Actual Duration", "Min batch time"], barmode="group",
                           title="Actual vs standard production time by day"), use_container_width=True)

elif page == "Downtime Analysis":
    f = d.groupby("Description")["Minutes"].sum().reset_index().sort_values("Minutes", ascending=False)
    f["Share %"] = f["Minutes"] / f["Minutes"].sum() * 100
    a, c = st.columns(2)
    a.plotly_chart(px.bar(f, x="Minutes", y="Description", orientation="h", title="Downtime minutes by factor"), use_container_width=True)
    c.plotly_chart(px.bar(f, x="Description", y="Share %", title="Contribution to total downtime (%)"), use_container_width=True)
    st.plotly_chart(px.bar(d[d["Minutes"] > 0], x="Product", y="Minutes", color="Description",
                           title="Downtime by product and factor"), use_container_width=True)
    st.dataframe(f.round(1), hide_index=True)

elif page == "Operator Performance":
    o = by("Operator")
    a, c = st.columns(2)
    a.plotly_chart(px.bar(o, x="Operator", y="Batches", title="Batches handled"), use_container_width=True)
    c.plotly_chart(px.bar(o, x="Operator", y="Efficiency %", title="Production efficiency by operator"), use_container_width=True)
    a.plotly_chart(px.bar(o, x="Operator", y="Avg Excess", title="Average excess time (min)"), use_container_width=True)
    e = d[(d["Operator Error"] == "Yes") & (d["Minutes"] > 0)]
    c.plotly_chart(px.bar(e, x="Operator", y="Minutes", color="Description", title="Operator-related downtime by category"), use_container_width=True)
    st.write("Product mix per operator (batch counts) - compare operators with this in mind:")
    st.dataframe(pd.crosstab(b["Operator"], b["Product"]))
    st.dataframe(o.round(1), hide_index=True)

else:
    p = by("Product")
    a, c = st.columns(2)
    a.plotly_chart(px.bar(p, x="Product", y="Batches", title="Production volume"), use_container_width=True)
    c.plotly_chart(px.bar(p, x="Product", y=["Avg Actual", "Avg Min"], barmode="group", title="Actual vs minimum time (avg min)"), use_container_width=True)
    a.plotly_chart(px.bar(p, x="Product", y="Efficiency %", title="Efficiency by product"), use_container_width=True)
    c.plotly_chart(px.bar(p, x="Product", y="Total Downtime", title="Total recorded downtime"), use_container_width=True)
    st.dataframe(p.round(1), hide_index=True)