# Appeal Kit

**Live:** https://appeal-kit-psi.vercel.app (free, no sign-up). This repo is the earlier Streamlit version; the current site is a FastAPI app on Vercel.

Wake County, NC sets the value your property tax is based on. Appeal Kit takes a Wake address, compares the county's
assessed value with recent qualified sales of similar homes nearby, shows where the assessment sits against those sales,
and builds a PDF of the evidence. It is a free, self-help research tool: **not legal, tax or appraisal advice**, no
recommendations, and it never represents anyone.

## How it works
1. **Find the home** in Wake's parcel file (strict address or Real Estate ID match; no guessing between two parcels).
2. **Pick comparable sales**: qualified (arm's-length) sales from the same Wake neighborhood code, falling back to a
   1-mile radius from Wake's address coordinates, then the township.
3. **Adjust each sale to the home** for land, heated area, age and county quality grade. Every adjustment is itemized and
   adds up to the dollar.
4. **Report the position** of the assessment (above, within or below the adjusted range) and how strong the evidence is.
5. **PDF packet**: comparable-sales table, map, adjustments, and Wake's filing steps and deadlines.

All math is plain, deterministic and unit-tested. No AI touches a number.

## How it was tested
Pass/fail lines were written down **before** each test ran, and never moved after.

| Test | Result | Outcome |
|---|---|---|
| Accuracy on held-out real sales | 7.17% median error, 64% within 10% (Zillow's own off-market error is about 7%) | Between the pass and kill lines |
| Homes with strong evidence (43% of homes) | 5.13% median error, 76% within 10% | Pass |
| Would an "appeal" verdict be trustworthy? | 22.3% of "appeal" verdicts were homes that sold at or above their assessment, vs a 15% limit | **Fail, so the verdict was turned off.** The site shows position and evidence strength only. |
| Same test on fresh Dec 2026 + Jan 2027 sales | Engine frozen at a git tag before the data existed | Pending (January 2027) |

Other checks: about 3,300 adversarial real address queries with zero wrong matches; the packet red-teamed against
Wake's 2027 Board of Equalization and Review rules; security review of the web app (rate limits, security headers, no
cookies, no address logging).

## Data
Wake County Tax Administration public data files, downloaded by hand (the county does not permit automated downloads);
Parcel Address Points from Wake County Open Data (CC-BY-4.0, credit: Wake County GIS). No owner names are kept.
Until Wake publishes 2027 values (by Jan 22, 2027), results use 2024 assessed values and are marked PREVIEW.
Data snapshot: 20261216.

## Limits
No market-time adjustment; weakest on lots over 5 acres and homes 45+ years old; no real filing outcomes yet.

## Run it
`pip install -r requirements.txt && streamlit run streamlit_app.py`

Built by Krish Pammi Theageeswar (Raleigh, NC). Python, pandas, reportlab, Streamlit, FastAPI.
