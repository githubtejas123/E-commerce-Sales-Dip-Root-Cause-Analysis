"""Generates a synthetic e-commerce orders table in SQLite (ecommerce.db).
The data is made up for practice. A payment problem is built into one two-week window
so the RCA in rca.py has something to find."""
import random, sqlite3
import datetime as dt
import pandas as pd

random.seed(7)
START, DAYS = dt.date(2026, 1, 1), 120
ANOM_START, ANOM_END = dt.date(2026, 3, 9), dt.date(2026, 3, 22)

cities = {"Bengaluru": 0.28, "Mumbai": 0.22, "Hyderabad": 0.18, "Pune": 0.16, "Chennai": 0.16}
cats = {"Electronics": (4200, 0.18), "Fashion": (1500, 0.27), "Grocery": (650, 0.30),
        "Home": (2100, 0.14), "Beauty": (900, 0.11)}
devices = {"Android App": 0.46, "iOS App": 0.22, "Mobile Web": 0.20, "Desktop Web": 0.12}
payments = {"UPI": 0.45, "Credit/Debit Card": 0.28, "COD": 0.17, "Net Banking": 0.10}

rows, oid = [], 1
for d in range(DAYS):
    day = START + dt.timedelta(days=d)
    n = int(random.gauss(175, 10) * (1.18 if day.weekday() >= 5 else 1.0) * (1 + d * 0.0006))
    for _ in range(n):
        city = random.choices(list(cities), weights=cities.values())[0]
        cat = random.choices(list(cats), weights=[v[1] for v in cats.values()])[0]
        dev = random.choices(list(devices), weights=devices.values())[0]
        pay = random.choices(list(payments), weights=payments.values())[0]
        value = round(max(150, random.lognormvariate(0, 0.45) * cats[cat][0]), 0)
        # normal failure rates
        p_fail = {"UPI": 0.035, "Credit/Debit Card": 0.03, "COD": 0.0, "Net Banking": 0.05}[pay]
        # the built-in problem: UPI on the Android app fails far more for two weeks
        if ANOM_START <= day <= ANOM_END and pay == "UPI" and dev == "Android App":
            p_fail = 0.40
        p_cancel = 0.04 + (0.05 if pay == "COD" else 0)
        delivery = max(1, round(random.gauss(3.0, 0.9)))
        # smaller side issue: Pune deliveries run slow in the same window and cause some cancels
        if ANOM_START <= day <= ANOM_END and city == "Pune":
            delivery += 2
            p_cancel += 0.05
        r = random.random()
        status = "Failed Payment" if r < p_fail else ("Cancelled" if r < p_fail + p_cancel else "Delivered")
        rows.append((oid, day.isoformat(), f"C{random.randint(1, 9000):05d}", city, cat, dev, pay, value,
                     status, delivery if status == "Delivered" else None))
        oid += 1

df = pd.DataFrame(rows, columns=["order_id", "order_date", "customer_id", "city", "category",
                                 "device", "payment_method", "order_value", "status", "delivery_days"])
con = sqlite3.connect("ecommerce.db")
df.to_sql("orders", con, if_exists="replace", index=False)
con.close()
print(len(df), "orders written to ecommerce.db")
