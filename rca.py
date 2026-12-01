"""Root cause analysis on the sample orders table.
Run generate_data.py first, then: python rca.py
Prints each step of the analysis and saves three charts to charts/."""
import re, sqlite3, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

pd.set_option("display.width", 160)
con = sqlite3.connect("ecommerce.db")
sql = open("queries.sql").read()
Q = {m.group(1): m.group(2) for m in re.finditer(r"-- name: (\w+)\n(.*?)(?=\n-- name:|\Z)", sql, re.S)}
run = lambda name, **kw: pd.read_sql(Q[name].format(**kw) if kw else Q[name], con)
os.makedirs("charts", exist_ok=True)

# Step 1: confirm the drop
weekly = run("weekly_trend")
print("STEP 1  Weekly trend\n", weekly.to_string(index=False), "\n")
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(weekly["week_start"], weekly["revenue"] / 1e6, marker="o")
ax.set_title("Weekly delivered revenue (INR million)"); ax.set_ylabel("INR million")
ax.tick_params(axis="x", rotation=60); fig.tight_layout(); fig.savefig("charts/1_weekly_revenue.png", dpi=130); plt.close(fig)

# Step 2: split revenue into orders x order value
ps = run("period_summary").set_index("period")
b, d = ps.loc["before"], ps.loc["dip"]
print("STEP 2  Before vs dip\n", ps, "\n")
rev_chg = 100 * (d.revenue - b.revenue) / b.revenue
ord_chg = 100 * (d.delivered_orders - b.delivered_orders) / b.delivered_orders
aov_chg = 100 * (d.aov - b.aov) / b.aov
print(f"Revenue {rev_chg:+.1f}%  |  delivered orders {ord_chg:+.1f}%  |  AOV {aov_chg:+.1f}%\n")

# Step 3: find which segments moved
for dim in ["city", "category", "device", "payment_method"]:
    t = run("revenue_change_by_dimension", dim=dim)
    print(f"STEP 3  Revenue change by {dim}\n", t.to_string(index=False), "\n")

# Step 4: narrow to payment method x device
fr = run("failure_rate_by_payment_device")
print("STEP 4  Failed-payment rate by payment method and device\n", fr.to_string(index=False), "\n")
top = fr.head(6).iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 4))
y = range(len(top)); lbl = top["payment_method"] + " / " + top["device"]
ax.barh([i - 0.2 for i in y], top["fail_pct_before"], height=0.4, label="Before")
ax.barh([i + 0.2 for i in y], top["fail_pct_dip"], height=0.4, label="During dip")
ax.set_yticks(list(y)); ax.set_yticklabels(lbl); ax.set_xlabel("Failed payments (% of attempts)")
ax.set_title("Where payments failed"); ax.legend(); fig.tight_layout(); fig.savefig("charts/2_failure_rate.png", dpi=130); plt.close(fig)

# Step 5: pin down the dates
daily = run("daily_upi_android_failure")
bad = daily[daily.fail_pct > 15]
print(f"STEP 5  UPI on Android app: failure rate above 15% from {bad.order_date.min()} to {bad.order_date.max()} ({len(bad)} days)\n")
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(pd.to_datetime(daily.order_date), daily.fail_pct); ax.set_ylabel("Failed payments (%)")
ax.set_title("UPI on Android app: daily failed-payment rate"); fig.tight_layout(); fig.savefig("charts/3_upi_android_daily.png", dpi=130); plt.close(fig)

# Step 6: size the impact and rule out the other suspect
row = fr[(fr.payment_method == "UPI") & (fr.device == "Android App")].iloc[0]
base_rate = row.fail_pct_before / 100
attempts = pd.read_sql("SELECT COUNT(*) n, AVG(order_value) v FROM orders WHERE payment_method='UPI' AND device='Android App' AND order_date BETWEEN '2026-03-09' AND '2026-03-22'", con).iloc[0]
excess = row.failed_orders_dip - base_rate * attempts.n
lost = excess * attempts.v
print(f"STEP 6  Excess failed orders: about {excess:.0f}; estimated revenue lost: about INR {lost:,.0f} "
      f"({100 * lost / (b.revenue - d.revenue):.0f}% of the INR {b.revenue - d.revenue:,.0f} drop)\n")
print("Side check on Pune\n", run("pune_check").to_string(index=False))
