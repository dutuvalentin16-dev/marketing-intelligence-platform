# BI import and analyst workflow

Import `docs/campaign_daily.csv` into a BI tool (Power BI, Tableau or a spreadsheet). Its grain is day × campaign. `spend_cents`, `clicks` and `impressions` are blank for channels with unmeasured media cost. All monetary values are integer euro cents. Convert them to currency by dividing by 100. Do not treat blank costs as zero or mix unpaid revenue into paid ROAS.

Example Power BI DAX measures, using the imported table named `campaign_daily` (illustrative, not executed in Power BI):

```dax
Revenue EUR = DIVIDE(SUM(campaign_daily[revenue_cents]), 100)
Paid Spend EUR = DIVIDE(SUM(campaign_daily[spend_cents]), 100)
Session CVR = DIVIDE(SUM(campaign_daily[purchases]), SUM(campaign_daily[sessions]))
Paid Revenue EUR = CALCULATE([Revenue EUR], FILTER(campaign_daily, NOT ISBLANK(campaign_daily[spend_cents])))
Paid ROAS = DIVIDE([Paid Revenue EUR], [Paid Spend EUR])
Paid New Buyers = CALCULATE(SUM(campaign_daily[new_buyers]), FILTER(campaign_daily, NOT ISBLANK(campaign_daily[spend_cents])))
Paid Media CAC = DIVIDE([Paid Spend EUR], [Paid New Buyers])
```

Format conversion as a percentage, money as EUR and ROAS as a ratio. Slice by day, channel and campaign. The public dashboard uses the same metric contracts. The snapshot JSON also contains global cohort and experiment aggregates; those do not respond to campaign filters. Do not join the cohort or experiment aggregates directly to campaign/day facts, since their grains and populations differ.

For a real GA4/BigQuery integration, a separate authorized pipeline would need explicit event/session identifiers, channel mapping, deduplication, currency normalization, consent handling, and a separately joined campaign/day cost source. Those integrations are not part of this synthetic portfolio project.
