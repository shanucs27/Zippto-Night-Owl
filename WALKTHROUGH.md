# Walkthrough and interview preparation (Hinglish)

You should understand and independently verify the calculations before submitting. The interview may ask about cleaning, margin and causality.

## 60-second story

"Zippto ne midnight delivery launch ki thi. Maine v1.1 dataset ke 340,249 raw events ko clean karke 316,981 delivered orders nikale. Since launch 173,726 orders hain, jisme 29,343 (16.89%) night orders hain. Night repeat 85.72% hai, lekin per order ₹21.52 loss hai because nightly store cost ₹20.61 lakh hai. Fee waiver randomized test me frequency 14.85% improve hui, but variable contribution per assigned user ₹12.48 kam ho gaya. Week 16 me lift almost zero hai. My recommendation: blanket waiver band, targeted pricing pilot, Hyderabad/Gurugram store nights optimize, then re-test."

## Why did you clean duplicates by ID?

Raw exact duplicates = 1,133. But normalized IDs duplicate = 3,702. Same event app me IST and legacy POS me UTC ho sakta hai, city Mumbai/Bombay ho sakti hai. First normalize both; then compare every field per order ID. All duplicate clusters agree. Drop one per ID. If conflicts had remained, investigate, never arbitrary drop. Refund IDs end in -R and are separate events; link to original ID *after* dedup.

Example: 2026-09-27 20:30 UTC = 2026-09-28 02:00 IST → night and since launch. UTC ko direct hour use karoge toh wrong classification. 17,710 raw UTC rows change night/day classification, 201 change launch boundary.

Reconciliation: 340,249 − 3,702 duplicate IDs − 900 test events − 10,005 refund events (linked rather than counted) − 8,661 cancelled = 316,981 delivered.

## How exactly is contribution margin calculated?

Given cost sheet:
- Gross merchandise value (GMV) before discount.
- Net revenue = 22% × (GMV − discount) + delivery fee.
- Subtract hour-specific rider cost (night ₹58) + packaging ₹7.
- Subtract enabled store-night fixed cost: 16 × 56 × ₹2,300 = ₹20,60,800.
- Night variable CM = ₹14,29,286.57; full CM = −₹6,31,513.43.
- Divide by 29,343 night orders = −₹21.52.
- Day: +₹97.17/order; no day store cost given.

Why create a store calendar? If a store receives zero orders, it still costs ₹2,300. Aggregating only existing orders will miss those nights. Cross join 16 stores × 56 dates = 896 rows, left join counts, fill missing with 0. This dataset happens to have zero idle nights. Artificial empty-night test confirms we would include them.

Refund caveat: cost sheet explicitly defines revenue using gross GMV less discount. Refunds reduce net GMV. Report separate sensitivity deducting 22% of refunded GMV (night CM −₹24.36); conclusion unchanged. Actual returned-goods cost recovery not supplied.

## Experiment (understand this well)

Randomized user groups = 21,098 free and 20,902 control, all 42,000 retained.
- Intention-to-treat: 15,754 ÷ 21,098 = 0.7467; 13,589 ÷ 20,902 = 0.6501.
- Relative lift = (0.7467 / 0.6501 − 1) × 100 = 14.85%.
- Difference 0.0966 night orders/user, 95% CI [0.0670, 0.1262]; p=1.66×10⁻¹⁰.
- Conversion 21.528% vs 21.175%: difference +0.353 percentage points, interval includes zero (p=0.377). AOV difference ₹0.99 not significant.
- Variable CM/user: ₹27.82 vs ₹40.30, delta −₹12.48, CI [−₹14.16, −₹10.80]. Fixed costs shared: full CM/order comparing arms is descriptive.
- SRM chi-square p=0.339: counts are compatible with 50/50. Cities and baseline order/GMV balance pass; signup age slight statistically detectable SMD −0.026; adjustment confirms effects.
- One user can order several times, so treating orders as independent creates false precision. Use customer-level inference incl. zeros. For AOV use ratio of sums with user-clustered influence instead of averaging individual AOVs.
- Week 9 lift +36.57%, week 16 −0.03%. Late vs early user-level difference in treatment effect −0.0119 orders/user/week (significant). Novelty likely, not guaranteed; user activity and shared store/rider interference might matter.

Could the experiment be wrong? A valid randomization still has uncertainty. Assignment is not proof of actual experience (though fee compliance checks pass for delivered night orders); missing failed/abandoned orders, interference, arm sharing stores, eight-week horizon, refund economics, and novelty limit extrapolation. No proof of permanent habit.

## Bonus

Night users' day order frequency falls slightly (3.454 → 3.439); other users increase slightly. This is observational and selected by future usage. Randomized day-frequency impact +0.033, CI crosses zero. No causal daytime lift established.

Forecast: eight weeks of observed night demand. Compare drift model to trailing four-week mean using rolling-origin one-step MAE. Drift MAE 87.5; mean 89.1. Predict 3,480, 3,421, 3,363, 3,305 for weeks 17–20. Scenario band is heuristic, not calibrated; policy changes could invalidate forecast.

"Ask the data" is a deterministic question router using filtered computations (not generative AI or a fabricated chatbot).

## 3-minute live demo

1. Open public dashboard; default week 9–16 and all cities. Show orders, net GMV, repeat, on-time.
2. Select only Night: 29,343, negative ₹21.52/order, 85.72% repeat.
3. Open Unit economics; explain revenue → rider → packaging → store cost → CM. Drill Hyderabad vs Bengaluru and show hourly heatmap.
4. Open Experiment: primary frequency and margin CIs, weekly treatment effect, balance checks, no conversion/AOV significance.
5. Show Data quality & SQL: count reconciliation and query for Q6/Q12.
6. Open forecast/day spillover and ask-data router.
7. Open report page 1 and conclude: no blanket waiver, focus on targeted tests and city cost structure.

## AI judgment (be honest)

AI helped draft the pipeline, SQL, tests, dashboard and report. An exact-row duplicate count of 1,133 is insufficient; canonicalized ID count 3,702 is correct. Independently rerun assertions, SQL and dashboard tests; manually inspect raw rows and the formula. Explain what you learned/changed personally and disclose assistance. Do not say you did unaided analysis or claim the official answer key was checked. 
