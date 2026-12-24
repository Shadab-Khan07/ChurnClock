# Study design and model card

## Population and endpoint

The supplied sample contains 100,000 distinct IDs from one historical training split with no recorded previous churn. The target is time from first observed subscription start to expiry associated with a 30-day nonrenewal gap. The event day excludes that confirmation window. Follow-up ranged from 1 to 820 days. An observed 67,870 churn events and 32,130 right-censored episodes give an event fraction of 67.87% over unequal observation periods. Kaplan–Meier median survival is 201 days (95% CI 198–211). The raw median follow-up of 131 days answers a different question.

The original source audit reports a 25-episode difference between the mirror and the published study. We verified the supplied CSV hash and schema. We did not independently reconstruct the events, verify the original calendar split, or recover administrative censoring dates. Returning subscribers, lifetime tenure and other businesses are outside this study.

## Input decisions

| Field | Decision and evidence |
| --- | --- |
| duration_days, event | Used jointly for time and event status. censored is checked as the complement. All three stay out of predictors. |
| customer_id | Integrity and uniqueness only. Batch scoring uses safe fictional aliases. |
| payment_plan_days | Retained as a baseline code. 4,338 zero-day records had list price zero, 3,984 had positive payment and 95.39% had observed events. The zero code is ambiguous. Never divide by this value or assume a free trial. |
| plan_list_price | Excluded. Its Pearson correlation with days was 0.982 on training data. |
| actual_amount_paid | Complete at baseline. Raw amounts correlate 0.936 with plan days on training. The primary model uses categories jointly, avoiding competing linear slopes. The diagnostic Cox fit uses a zero-payment flag. Currency is unverified. |
| is_auto_renew | Use its value after the last transaction on the first day. A later switch is not substituted. |
| is_cancel | Excluded because of its proximity to cancellation intent and timing risk. |
| days_since_reg_init, city, registered_via, registration_missing | Excluded. Each of the first three has 18,216 blanks. Missing registration coincides with 76.83% observed events vs 65.87% when present. It can identify source coverage. |
| gender, age_at_start, age_flag | Excluded. Gender has 59,098 blanks and age has 59,792. Baseline availability and later profile updates are uncertain. |

No incomplete profile was dropped. All three scoring fields were complete. No imputer was fit. Missing batch values trigger explicit errors. Duration equalled plan length in 18.557% of rows. This can reflect genuine single-plan spells. The resulting signal is usable only if the original terms were actually known at the scoring point. An existing customer's updated plan would violate this contract.

## Reproducibility

In the activated Python 3.12 environment, run from the project root. In Windows PowerShell use .\.venv\Scripts\python.exe in place of python if needed. Keep the supplied CSV outside any public repository. Substitute the real location and retain the original bytes, including line endings.

```bash
python -m pip install -r training.txt
python train.py --csv "../ChurnClock_KKBox_100k(2).csv"
python sensitivity.py --csv "../ChurnClock_KKBox_100k(2).csv"
python train.py --demo
```

The first training command checks SHA-256 against the supplied audit and replaces only private/model.json on success. The demo command generates fictional plan assignments, failure times and censoring times with seed 193, then replaces demo/model.json. Restart after training. The original preparation script is unnecessary for these steps.

1. Split by unique subscriber, stratified on event, with seeds 42 then 43. Train has 70,000 starts and 47,509 events. Validation has 15,000 and 10,181. Test has 15,000 and 10,180. The test partition is held out from fitting and selection. The owner’s earlier EDA and the descriptive curves cover the full sample.
2. Form training groups from plan days, paid amount and renewal. Keep combinations with ≥500 training starts separate. Pool the remainder within zero, 1–21, 22–31, 32–120, 121–365 and 366+ day bands. These pragmatic thresholds limit sparse cells. A pooled prediction loses payment and renewal detail. Evaluation covers rarer combinations through these bands. Serving accepts only combinations seen at least 30 times in training, covering 14,919 of 15,000 test starts. The public demo has its own artificial catalogue.
3. Compare overall Kaplan–Meier, Cox with six indicator terms, Cox with group indicators and separate Kaplan–Meier curves per group. Cox uses Efron ties, a Breslow baseline and L2 penalty 0.01. An initial optimizer convergence warning led to a smaller starting step of 0.1 and stronger regularization. The final run treats convergence warnings as errors. Numerical failures are discarded. Both Cox fits use the same final settings.
4. Use the minimum validation integrated Brier score over days 1–90. Freeze that training fit. The script stops for review if a different estimator wins. No test score chooses the winner. The segmented nonparametric fit captures different timing patterns without a constant hazard ratio. Few distinct baseline profiles make this lightweight alternative practical. No survival forest was needed.
5. Write aggregate step functions, support bounds, model comparisons, Cox summaries and calibration statistics to JSON. Runtime uses cached read-only inference. The app never reads the source CSV or retrains.

## Estimation and evaluation

For event day u with d events among n at risk, multiply survival by (1 − d/n). Censoring removes a subscriber from later risk sets. Pointwise 95% confidence bands use lifelines' Greenwood log-log intervals. Inverting the bands gives median confidence limits. Estimates beyond support are withheld.

At completed tenure t the forecast is 1 − S(t+h)/S(t). The median remaining time is the earliest positive h with S(t+h)/S(t) ≤ 0.5. There is no fitted tail. Each curve ends when fewer than 30 are at risk just before the day, estimated censoring survival falls below 10%, or estimated survival reaches zero. These conservative design rules do not guarantee precision. Even a displayed 0% can reflect a small event-free sample.

At each landmark t in 0, 30, 90 and 180, include records observed beyond t whose training group supports another 90 days. Every comparator uses the same subset. Harrell's C ranks by 90-day churn probability, counts events through day 90 and keeps later observations comparable to day-90 events. Equal risks receive half credit. Comparable-pair selection can bias C under heavy censoring.

For the Brier score, estimate censoring survival G within each training segment, handling events before same-day censoring. At absolute horizon u = t+h, weight observed events at v ≤ u by G(t)/G(v−). Weight records observed beyond u by G(t)/G(u). Other records receive zero weight. Divide weighted squared probability errors by the eligible scored count. Integrate daily values from 1 to 90 by the trapezoid rule and divide by 89. Calibration uses normalized weighted event fractions and unweighted mean predictions in fixed ten-percentage-point bins with at least 30 people. Empty or small bins are hidden, while overall summaries retain everyone scored. Independent censoring within group and stable censoring across splits are assumptions.

Scaled Schoenfeld residual tests use the KM time transform on a deterministic 5,000-row training subsample refit (seed 43). Four terms pass the Bonferroni flag threshold 0.05/6, including zero payment, zero plan, short and long plans. The hazard ratios shown come from the full training fit. Their intervals are approximate under regularization. For example, auto-renew on has an adjusted HR of 0.391, while zero payment has 6.032. Treat these as descriptive associations, especially where proportionality fails. A nonsignificant test cannot prove proportionality.

## Operational economics

The editable overview assumes one month of value per expected churn within the next 30 days. At USD 12 and about 5,175.8 expected churns among the 15,000 test starts this gives roughly USD 62,109. Batch exposure uses each alias's hypothetical monthly USD, rounded to cents per row. The calculation ignores billing timing, margin, retention after the month, recovery and treatment effects. Recorded KKBox payments are never converted to USD.

Illustrative outreach thresholds use break-even probability = contact cost / expected incremental benefit conditional on otherwise churning. With a hypothetical USD 10 benefit after allowing for success, USD 1 reminders break even at 10% and USD 3 reviews at 30%. Validate these assumptions using randomized holdouts, consent, net retained margin and opt-outs. A high-risk account may be impossible to retain.

## Source review

- [Competition rules](https://www.kaggle.com/c/kkbox-churn-prediction-challenge/rules) describe limited data uses. Check applicable conditions and acceptance.
- [Research mirror](https://huggingface.co/datasets/pytorch-survival/kkbox/tree/65880311c678a39b2c87445c834549b5d12c1e46) lacks a clear grant for public redistribution of trained outputs.
- [Processing reference](https://github.com/havakv/pycox/blob/master/pycox/datasets/from_kkbox.py) and [Kvamme, Borgan and Scheel](https://jmlr.org/papers/volume20/18-424/18-424.pdf) provide background.

Public distribution rights for the research artifact could not be established. Keep the research edition private. The separately packaged public example contains simulated outcomes and a separate model. No statement here grants rights to third-party data.
