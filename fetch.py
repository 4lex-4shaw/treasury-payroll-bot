#!/usr/bin/env python3
"""Daily Treasury Statement: withheld income & employment (payroll) tax deposits.

Builds one continuous daily series from the Fiscal Data API (no API key, stdlib only):
  * 2005-10-03 .. 2023-02-13  Table IV  federal_tax_deposits
        tax_deposit_type = "Withheld Income and Employment Taxes"
  * 2023-02-14 .. present     Table II  deposits_withdrawals_operating_cash
        transaction_catg = "Taxes - Withheld Individual/FICA"
Treasury redesigned the DTS on 2023-02-14; if dates ever overlap, the newer table wins.
Amounts are $ millions. The full history (~5k rows, 2 requests) is re-pulled each run,
so late revisions are picked up automatically.
"""
import csv, json, os, sys, time, urllib.parse, urllib.request

BASE = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "withheld_taxes_daily.csv")

SOURCES = [  # (endpoint, filter, today, mtd, fytd, label) -- later entries win on overlap
    ("federal_tax_deposits", "tax_deposit_type:eq:Withheld Income and Employment Taxes",
     "tax_deposit_today_amt", "tax_deposit_mtd_amt", "tax_deposit_fytd_amt", "Table IV (pre-2023-02-14)"),
    ("deposits_withdrawals_operating_cash", "transaction_catg:eq:Taxes - Withheld Individual/FICA",
     "transaction_today_amt", "transaction_mtd_amt", "transaction_fytd_amt", "Table II (2023-02-14+)"),
]


def get(url, tries=4):
    req = urllib.request.Request(url, headers={"User-Agent": "treasury-payroll-bot"})
    for i in range(tries):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # transient API hiccups
            if i == tries - 1:
                raise
            print(f"retry {i + 1}: {e}", file=sys.stderr)
            time.sleep(5 * (i + 1))


def fetch(endpoint, flt, today, mtd, fytd):
    fields = ",".join(["record_date", today, mtd, fytd])
    rows, page = [], 1
    while True:
        qs = urllib.parse.urlencode({"filter": flt, "fields": fields, "sort": "record_date",
                                     "page[size]": 10000, "page[number]": page},
                                    safe=":,/", quote_via=urllib.parse.quote)  # %20, not +
        j = get(BASE + endpoint + "?" + qs)
        rows += j["data"]
        if page >= j["meta"]["total-pages"]:
            return rows
        page += 1


def num(v):
    return "" if v in (None, "", "null") else v


def main():
    series = {}
    for endpoint, flt, today, mtd, fytd, label in SOURCES:
        rows = fetch(endpoint, flt, today, mtd, fytd)
        if not rows:
            sys.exit(f"ERROR: {endpoint} returned no rows for {flt!r} (schema change?)")
        for r in rows:
            series[r["record_date"]] = (num(r[today]), num(r[mtd]), num(r[fytd]), label)
        print(f"{endpoint}: {len(rows)} rows {rows[0]['record_date']}..{rows[-1]['record_date']}")

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    tmp = OUT + ".tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["record_date", "withheld_today_mil", "withheld_mtd_mil", "withheld_fytd_mil", "source"])
        for d in sorted(series):
            w.writerow([d, *series[d]])
    os.replace(tmp, OUT)
    dates = sorted(series)
    print(f"wrote {len(dates)} rows {dates[0]}..{dates[-1]} -> {OUT}")


if __name__ == "__main__":
    main()
