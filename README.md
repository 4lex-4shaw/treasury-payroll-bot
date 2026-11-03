# Treasury payroll bot

Daily withheld income & employment tax deposits (the payroll-tax line of the Daily Treasury Statement), refreshed every weekday by GitHub Actions. No API keys, no dependencies, no servers.

**Output:** `data/withheld_taxes_daily.csv`, one row per business day from **2005-10-03** to the latest DTS, in $ millions.

| column | meaning |
|---|---|
| `record_date` | DTS date |
| `withheld_today_mil` | deposits that day |
| `withheld_mtd_mil` / `withheld_fytd_mil` | month- and fiscal-year-to-date |
| `source` | which DTS table the row came from |

## Where the series comes from

Treasury's Fiscal Data API (`api.fiscaldata.treasury.gov`):

- **2005-10-03 to 2023-02-13:** Table IV, *Withheld Income and Employment Taxes*
- **2023-02-14 onward:** Table II, *Taxes - Withheld Individual/FICA*

Treasury redesigned the DTS on 2023-02-14, so the two segments are stitched at that date. They measure the same thing, but check the `source` column if you are studying anything sensitive to the format change. 2005-10-03 is the start of Treasury's machine-readable DTS history.

## Setup (one time)

1. Create a new **private** GitHub repo and upload these files (keep the `.github` folder).
2. The first push triggers a full backfill (about a minute). Watch it under the **Actions** tab.
3. If the run fails on `git push`, go to **Settings → Actions → General → Workflow permissions** and choose *Read and write*.

After that it runs on its own at about 5–6pm ET each weekday, after the DTS posts. Each run re-pulls the full history (two API calls), so Treasury revisions are picked up, and it commits only when something changed. Use **Actions → Refresh Treasury payroll data → Run workflow** to refresh by hand.

Run locally with `python3 fetch.py` (Python 3.8+, standard library only).
