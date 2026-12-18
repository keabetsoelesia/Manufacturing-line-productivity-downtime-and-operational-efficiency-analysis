# Manufacturing Line Productivity, Downtime and Operational Efficiency Analysis

AnalystLab Africa Experience Lab Internship Programme | Week 8 
An analysis of soda bottling production data: how efficiently the line runs against minimum batch times, which downtime factors cause the most delay, and how operators and products compare. Built with Python (pandas, Plotly) and presented in a four-page dashboard.

## Business problem

Management wants to know:

1. How efficient the production line is compared with the minimum expected production time
2. Which downtime factors contribute most to delays
3. Whether production performance differs across operators
4. Whether particular operators are linked to specific operator-related errors
5. Which products take longer relative to their minimum batch time
6. What improvements could reduce downtime

## Dataset

`Manufacturing_Line_Productivity.xlsx` (supplied by AnalystLab Africa) has four tables:

| Table | Contents |
|---|---|
| Line productivity | 38 batches: date, product, batch, operator, start and end time |
| Products | 6 products: flavour, size, minimum batch time |
| Downtime factors | 12 factors, each flagged as operator-related or not |
| Line downtime | Downtime minutes per batch, one column per factor (wide format) |

Records cover 29 August to 3 September 2024, with 4 operators. The workbook is not included in this repository. Place your copy in `data/Manufacturing_Line_Productivity.xlsx` to reproduce the results.

## Repository structure

```
.
├── analysis.py              # cleaning, transformation and analysis (Tasks 1-5)
├── dashboard.py             # builds the static 4-page dashboard (dashboard.html)
├── app.py                   # interactive Streamlit dashboard with filters
├── requirements.txt
├── data/                    # place the source workbook here
├── clean_batches.csv        # cleaned batch-level dataset (output)
├── clean_downtime_long.csv  # unpivoted downtime, one row per batch and factor (output)
├── downtime_by_factor.csv   # summary outputs
├── operator_summary.csv
├── product_summary.csv
├── dashboard.html           # static dashboard (output)
├── screenshots/             # dashboard page screenshots
└── report/                  # analytical report and presentation
```

## How to run

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
python -m pip install -r requirements.txt

python analysis.py                # cleans the data, prints results, writes the CSVs
python dashboard.py               # writes dashboard.html (open it in any browser)
streamlit run app.py              # optional: interactive dashboard with filters
```

Run `analysis.py` first, because the dashboards read the CSV files it creates.

## Method and assumptions

- **Midnight crossing:** if the end time is earlier than the start time, one day is added. One batch (422148) crosses midnight.
- **Unpivot:** Line downtime was reshaped from wide to long (38 batches x 12 factors = 456 rows) and joined to factors, products and operators.
- **Blank downtime cells** (395 of 456) are treated as no downtime recorded. This is an assumption.
- **Excess production time** = actual batch duration - minimum batch time.
- **Production efficiency (%)** = total standard time / total actual time x 100. Downtime is not added to batch duration, because elapsed time already includes it.
- **Operator-related downtime** uses only the factors flagged as operator errors in the Downtime factors table.

## Key findings

- Overall production efficiency was **64.0%** (2,470 standard minutes against 3,858 actual minutes), with 1,388 minutes above the minimum time.
- Recorded downtime equals excess time in every batch, so all 1,388 excess minutes are explained by recorded downtime.
- **Machine adjustment** (332 min, 23.9%), **machine failure** (254 min, 18.3%) and **inventory shortage** (225 min, 16.2%) account for 58.4% of downtime.
- Operator-related factors account for 776 minutes (55.9%) of downtime.
- Operator efficiency ranges from 60.9% to 66.8%, but operators handled different products and batch counts, so the data does not support ranking them.
- OR-600 has the lowest efficiency (44.4%) but only one batch.

## Dashboard

Four pages: Production Overview, Downtime Analysis, Operator Performance and Product Performance. `app.py` provides operator, product and date filters. `dashboard.html` is a static export of the same pages without slicers.

Power BI was not used. The dashboard is built with Plotly and Streamlit instead.

## Limitations

- 38 batches over six days, so findings are indicative, not conclusive.
- Uneven operator and product mix: OR-600 has one batch and one operator ran no CO-600 batches.
- The blank equals zero assumption may understate downtime if some blanks are missing records.
- Excess time and recorded downtime match exactly, so they cannot be compared independently.
- No statistical tests were run, because the sample is too small.
