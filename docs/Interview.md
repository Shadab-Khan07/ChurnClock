# Interview practice · ChurnClock

## A short introduction

“I studied when subscription customers leave. I used a sample of 100,000 first observed subscriptions. For 32,130 customers the observation period ended before I saw churn, so treating them as permanent non-churners would be misleading. I compared four survival models. Segment Kaplan–Meier had the lowest validation error. The app takes the original billing profile and current tenure, estimates churn over the next 30, 60 and 90 days, and ranks a list for an outreach experiment. A key finding was that ranking became weaker within similar plans.”

Describe your own work accurately. You prepared and explored the data and wrote the SQL. If asked about development, explain that AI assisted with the modeling pipeline, implementation and automated tests. Be ready to walk through the code you present.

## Explain the demo in simple words

Start with 30 days, payment 149, renewal off. In the private study the 30-day risk at signup is about 26.5%. Change tenure to 90. Risk over the following 30 days becomes about 11.5%. The billing inputs stayed the same. Knowing this customer has already remained active for 90 days changes the relevant comparison group.

**Hinglish cue** — “Agar customer 90 din se active hai, toh main pehle din se churn ki probability nahi dikha raha. Main dekh raha hoon ki 90 din tak active rehne walon mein se agle 30 din mein kitne churn kar sakte hain.”

## Questions to rehearse

**Why survival analysis?** A fixed classifier answers one window at a time. Survival analysis uses event time and observed follow-up, handles right censoring and lets us condition on elapsed tenure.

**What is right censoring?** If observation ends at day 75 while the account is active, we know it survived through 75. Its later outcome is unknown.

**How does Kaplan–Meier work?** At every event time multiply the previous survival probability by the fraction of the risk set that survived. If 2 of 10 churn and later 1 of the 8 remaining customers churns, survival becomes 0.8 × 7/8 = 0.70. A censored account leaves later risk sets without counting as a churn.

**How do you calculate conditional risk?** Divide survival at the future day by survival today and subtract from one. If S(90) = 0.8 and S(120) = 0.7, next-month churn probability is 12.5%. This is an arithmetic example.

**What does the median mean?** It is the first future day at which predicted remaining survival falls to 50% or below. If the curve never reaches that level within support, the median remains unknown.

**What did Cox regression add?** It estimates how covariates multiply the instantaneous hazard while sharing a baseline curve. The proportional hazards assumption requires those ratios to stay constant over time. Four of six diagnostic terms were flagged. The segmented curves allow different shapes at renewal dates.

**Why compare a second Cox model?** Giving Cox the same group labels tests whether richer features alone explain the improvement. With the same groups, validation IBS was 0.0825 for Cox and 0.0700 for separate survival curves.

**What does 0.8942 mean?** It measures ordering of comparable test pairs through 90 days using predicted 90-day risk. Tied predictions receive half credit. It is not classification accuracy. The score was 0.7243 among paid 30-day plans and 0.5000 within one identical profile. I would add verified pre-score engagement data to separate similar accounts.

**What is the Brier score?** It measures squared error of probability forecasts at a chosen time. Censoring weights compensate for missing outcomes under assumptions. The integrated score averages this over a time range. Lower is better. The day 1–90 test IBS was 0.0683.

**How did you check calibration?** Compare average predicted risk with censoring-weighted event frequency within bins. At signup, next-month average risk was 34.51% against 34.08% observed after weighting. The 70–80% bin overpredicted by about three percentage points.

**Why keep zero-day plans?** Zero may be a billing code. Many have positive payments. I kept them distinct and flag them for verification.

**How did you prevent leakage?** I used only the initial plan, payment and renewal setting. I excluded outcomes, customer IDs, cancellation, demographic and missingness fields. The train split defines the groups. Without original transactions I cannot independently verify the observation time.

**What did SQL contribute?** The original SQLite analysis checked sample size and event balance, compared observed churn fractions by renewal, counted plan types and examined payment and city patterns. Those are descriptive comparisons over unequal follow-up. The survival curves add a common time horizon.

**How would a business use it?** Prioritize a test of reminders, hold out a randomized group and track incremental renewals, net margin and opt-outs. Exposure is an assumed monthly value weighted by churn risk. It is neither realized loss nor recoverable savings.

**What would you improve?** Obtain permissioned timestamped data, reconstruct churn with a complete confirmation window, train on earlier cohorts, test later cohorts and measure drift. Revisit group support, calibration uncertainty, fairness and treatment uplift before any production use.
