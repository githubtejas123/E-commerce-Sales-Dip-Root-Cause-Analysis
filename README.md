# E-commerce Sales Dip: Root Cause Analysis (SQL + Python)

A practice project. Weekly revenue in a sample online store dropped for two weeks, and the job is to find out why using SQL queries and Python (pandas, matplotlib).

**The data is synthetic.** `generate_data.py` creates 22,776 made-up orders (1 Jan to 30 Apr 2026) in a SQLite database. A payment problem is built into one window so the analysis has something to find. Nothing here comes from a real company.

## Files

- `generate_data.py` - builds `ecommerce.db` (table `orders`)
- `queries.sql` - the SQL used in each step
- `rca.py` - runs the queries, prints each step, saves charts to `charts/`
- `charts/` - weekly revenue, failed-payment rates, daily UPI failure rate on Android
- `requirements.txt` - pandas, matplotlib

Run it with `python generate_data.py` and then `python rca.py`.

## Method

1. Confirm the drop on the weekly trend.
2. Split revenue into delivered orders and average order value (AOV), to see which one moved.
3. Compare the two weeks before the dip with the two weeks of the dip, by city, category, device and payment method.
4. Narrow to payment method and device, and compare failed-payment rates.
5. Find the exact start and end dates from the daily failure rate.
6. Estimate the revenue impact, and check a second suspect (Pune deliveries) to see how much it explains.

## What the sample data shows

- Revenue fell 12.2% between the two weeks before (23 Feb - 8 Mar) and the two weeks of the dip (9 - 22 Mar). Delivered orders fell 10.8% and AOV fell 1.5%, so this is an orders problem, not a basket-size problem.
- The drop was concentrated in the Android app (-24.6%) and UPI payments (-22.9%). iOS was up 2.3%.
- Failed payments for UPI on the Android app went from 1.8% to 38.6%. Every other payment and device combination stayed in a normal range.
- The daily rate was above 15% for exactly 14 days, 9 to 22 March, and then returned to normal.
- About 204 extra failed orders, worth roughly INR 4.06 lakh, came from this one combination. That is about 70% of the INR 5.80 lakh revenue drop.
- Pune is a smaller, separate issue in the same window: cancellations were 11.9% against 4.8% elsewhere, and delivery took 5.1 days against 3.0.

## Recommendations (for the made-up scenario)

1. Check the UPI integration on the Android app for the release or config change that went live on 9 March.
2. Add an alert on failed-payment rate by payment method and device, so a spike like this shows up the same day.
3. Look at Pune's delivery partner separately. It explains a small part of the drop.

The numbers show how the analysis works on sample data. They are not business findings.
