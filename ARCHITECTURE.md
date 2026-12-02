# Architecture and metric contracts

## Data model

- `media`: one row per day and campaign. Paid impressions, clicks and spend; nullable metrics for unpaid channels.
- `sessions`: one generated session per row with an internal fictional visitor ID, campaign/day foreign key, nested stage flags, integer-cent revenue and first-observed purchase flag.
- `experiment`: one independently randomized synthetic subject and binary outcome per row; 1,400 per arm, fixed horizon.
- `campaign_daily`: one row per campaign/day, joining session flags to the unique media row and grouping before export. Media fields are not summed over repeated session rows.
- `cohorts`: one row per month of first observed purchase, with distinct buyer counts for each complete subsequent month.

Only aggregate records are exported. Source records are generated in memory; no individual identifiers are persisted to the public snapshot.

## Metric definitions

| Metric | Definition |
|---|---|
| Revenue | Sum of fictional revenue in integer euro cents, credited to the purchasing session campaign |
| Conversion | Purchase sessions / sessions |
| AOV | Revenue / purchase sessions (one purchase per session) |
| CTR / CPC | Paid clicks / paid impressions; paid spend / clicks |
| Paid ROAS | Paid-attributed revenue / measured paid media spend |
| Paid media CAC | Measured paid spend / first-observed purchasers attributed to paid campaigns |
| Retention M+n | Distinct original cohort buyers purchasing in month n / original cohort buyers |

Ratios use summed numerator and denominator, never an average of campaign ratios. Zero denominators are unavailable; missing unpaid costs remain null. New buyers are defined by the first observed purchase across the entire dataset, not first-ever purchases. All reporting dates are Q1 2026, with complete calendar months. Future cohort cells are unavailable, not zero.

## Experiment

Fixed-horizon balanced two-arm synthetic trial, randomized assignment with a seeded shuffle; one binary outcome per subject. Primary outcome: conversion; two-sided pooled two-proportion z-test with alpha 0.05. Absolute effect = variant rate minus control rate. 95% difference interval uses Newcombe's Wilson-score combination. Relative lift is undefined if control rate is zero. No peeking, repeated comparisons, subgroup analysis or real product decision is implied.

## Scenario

For each paid channel, modeled attributed revenue equals scenario budget times full-quarter observed attributed revenue / measured spend. The allocations sum to the user-provided budget in integer cents. This is a linear sensitivity exercise, not causal estimation or marketing-mix modeling; no saturation, seasonality or channel interactions are modeled.

## Verification and privacy

The SQLite marts are reconciled against source counts and integer-cent sums. Tests independently recompute cohort retention and statistical reference cases. The public renderer regenerates the canonical fixture and rejects altered input. The public API only exposes aggregates from that fixture. CI regenerates the committed public outputs, checks deterministic drift, runs browser and container acceptance before deployment. No real data should ever be committed. Optional fonts are the only external browser resources; no tracking or live data requests are used.
