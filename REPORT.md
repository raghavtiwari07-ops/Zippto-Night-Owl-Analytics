# Zippto Night Owl | Round 2 analysis

## Decision (CFO memo)
Do not scale blanket free night delivery yet. Retain a limited, monitored pilot; test targeted fees and minimum baskets. Night contribution is INR -24.36/order versus +94.88/day. Hyderabad is the weakest night city at INR -54.67/order. Free delivery raises night frequency 14.85%, but night margin per assigned user falls INR 19.43 (95% CI -20.81 to -18.05). The lift in night conversion is not statistically clear. Risks: fixed-cost allocation, unknown long-term retention, incomplete costs and declining novelty. Reassess after a longer randomized test; monitor incremental total contribution and retention, not just orders.

## Definitions and cleaning
Night = 00:00 inclusive to 04:00 exclusive IST. Launch = 2026-09-28 00:00 IST. Last complete night is 2026-11-22. UTC Z timestamps converted to IST; naive app timestamps treated as IST. Deduplicate by order_id keeping first after normalization; remove test orders and cancelled orders. Refund rows (negative GMV, suffix -R) are linked to delivered parents and deducted from net GMV, not counted as orders. City aliases: Bombay/mumbai -> Mumbai; Bangalore/BLR/bengaluru -> Bengaluru; Gurgaon/gurugram -> Gurugram; Hyd/hyderabad -> Hyderabad. Case and whitespace normalized.
Raw 340,249; duplicate rows removed 3,702; unique 336,547; test rows removed 900; non-test cancelled 8,691; refund rows 10,005 retained for linkage, not order counts; delivered 316,981. Raw UTC rows 102,224. Refunds may be partial. Counts are sequential after deduplication.

## Unit economics
Revenue = 0.22 * (GMV - discount - refunded GMV) + delivery fee. Assumption: refunded GMV reduces goods revenue at 22%; delivery fee retained because refund rows have zero fee. Variable contribution = revenue - hourly rider cost - INR 7 packaging. Night fixed cost INR 2,300 per enabled store per night from launch through 22 Nov, allocated equally to delivered night orders in that store-night. Empty nights are included as aggregate overhead; there are 896 store-nights and zero empty nights in this extract. Day orders have no night fixed cost. Margin is contribution, not profit; no other overhead included. Hourly and city results can be computed from orders in analysis.sqlite after running pipeline. Allocation by experiment group is descriptive, not a causal marginal-cost estimate.

## Experiment
Intention-to-treat: all 42,000 assigned users, including zero-order users. Free 21,098; control 20,902; 50:50 sample ratio chi-square p=0.339 (no detected imbalance; not proof of randomization). User-level Welch tests and 95% CIs for differences; AOV uses ratio of sums with user-clustered delta-method CI. Unadjusted exploratory p-values; no multiple-testing correction.

- night_n: free 0.7467, control 0.6501, difference 0.0966, 95% CI [0.0670, 0.1262], p=1.661e-10.
- night_conversion: free 0.2153, control 0.2118, difference 0.0035, 95% CI [-0.0043, 0.0114], p=0.3773.
- night_aov: free 475.5359, control 474.5427, difference 0.9932, 95% CI [-4.2066, 6.1930], p=0.7081.
- night_margin: free -26.6898, control -7.2620, difference -19.4278, 95% CI [-20.8073, -18.0483], p=5.102e-166.
- day_n: free 3.4539, control 3.4213, difference 0.0326, 95% CI [-0.0260, 0.0912], p=0.2752.
- day_conversion: free 0.8657, control 0.8653, difference 0.0004, 95% CI [-0.0061, 0.0069], p=0.9049.
- day_aov: free 576.5433, control 574.0347, difference 2.5086, 95% CI [-0.2999, 5.3171], p=0.07999.
- day_margin: free 328.6572, control 323.6758, difference 4.9814, 95% CI [-0.9873, 10.9501], p=0.1019.

Weekly night orders/user: free-control gap declines from 0.0290 in week 0 to approximately zero in week 7. This is consistent with novelty decay, not proof of a time interaction; inspect weekly rates in experiment.json. No claim of durable habit formation.

## 12 answers
Exact executable SQL and results: outputs/queries.sql and outputs/answers.csv. Night=1, day=0. Run pipeline.py to recreate the SQLite tables before running SQL. Q2 is net GMV, not revenue. Q8 is customer repeat within the launch window, not retention across windows.

## Bonus: day behaviour
Among assigned users with any night order since launch, mean day orders = 3.4391 (8,968 users); among those without, 3.4373 (33,032). Difference is descriptive and near zero; conditioning on post-assignment behaviour is not causal. No demand forecast or chat is claimed.

## AI judgment
AI assisted with code structure, SQL and report drafting. Checks included raw-to-clean reconciliation, refund parent linkage, timezone conversion, city mapping and user-level denominators. One initial AI-generated normalization missed the alias 'Hyd', incorrectly splitting Hyderabad into two cities; checking raw unique values and store cities corrected it. This is an AI-assisted analysis, not a claim of independent human validation. Review assumptions and be prepared to explain them in the walkthrough.

## Answer table

Q1: [{"delivered_orders":316981}]

Q2: [{"city":"Bengaluru","net_gmv":32123771.7399999984},{"city":"Mumbai","net_gmv":29164027.4899999984},{"city":"Gurugram","net_gmv":17017372.6600000001},{"city":"Hyderabad","net_gmv":16815852.5199999996}]

Q3: [{"night_share_pct":16.8903906151}]

Q4: [{"night":0,"aov":575.3007707279},{"night":1,"aov":475.0759724636}]

Q5: [{"night":0,"ontime_pct":66.5840161238},{"night":1,"ontime_pct":80.3121698531}]

Q6: [{"night":0,"margin_per_order":94.8829263431},{"night":1,"margin_per_order":-24.3633251951}]

Q7: [{"city":"Hyderabad","margin_per_night_order":-54.673071804}]

Q8: [{"repeat_pct":85.7158786798}]

Q9: [{"night":0,"refund_pct":1.8103980846},{"night":1,"refund_pct":2.7187524107}]

Q10: [{"duplicate_rows_removed":3702}]

Q11: [{"raw_utc_rows":102224}]

Q12: [{"experiment_group":"control","night_orders_per_user":0.6501291742},{"experiment_group":"free_delivery","night_orders_per_user":0.7467058489}]

Queries for each row are in outputs/answers.csv and outputs/queries.sql.
