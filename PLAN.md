# PLAN.md

The team's working plan. Agents read and update this file, so a new session can pick up where
the last one stopped. Keep it short; replace old content instead of adding to it.

## Current goal
Finish the airline fuel hedging app for the December 8 demo: real data, verified textbook numbers,
critic review, deployment.

## Decisions so far
- 2026-12-03: prices in $/gal, time in years, rates and volatility as annual decimals.
- 2026-12-03: hedge with NYMEX heating-oil (NY Harbor ULSD) futures, 42,000 gal per contract;
  options priced with Black's model (European, expiring on the purchase date).
- 2026-12-03: option premiums carried to the purchase date at the risk-free rate.
- 2026-12-03: without a data file, the app uses Hull's Ch. 3 airline example and labels it.

## Next steps
1. Laura: data file. Download monthly prices from EIA (eia.gov, Petroleum & Other Liquids → Prices):
   U.S. Gulf Coast kerosene-type jet fuel spot price, and NY Harbor ULSD (heating oil) futures,
   contract 1, both in $/gal, over the same months (about 3-5 years). Save one CSV as
   `data/eia_jet-heatingoil_YYYY-MM-DD.csv` with columns `date,jet_spot,ho_futures`. Check that the
   app's "How much to hedge" tab shows the file. Fill in the README Data section (source, series
   names, date saved, units, monthly frequency, and whether EIA's terms allow it to be public).
   Commit both.
2. Sandra: verify and limitations. Look up the two Hull examples marked "TO VERIFY" in
   `tests/test_hedging.py` in our edition of Hull; replace "TO VERIFY" with the example or page
   number, and fix the expected number if the book differs. Write the README Limitations section.
   Commit both.
3. Lara: commit the code; run the critic in a new chat and log its findings in AI_LOG.md section 2.
4. Deploy on share.streamlit.io and add the link to the README.
5. Run the examiner; practice the demo, one part each.

## Open questions
- Does EIA's futures series come from a third-party vendor with its own terms? Check the EIA page.
