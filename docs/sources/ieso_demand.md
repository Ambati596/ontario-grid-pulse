# Source contract: IESO hourly Ontario and Market Demand

- Provider: IESO (Independent Electricity System Operator)
- Data Directory entry: "Ontario and Market Demand" > Related historical reports (Most Recent: csv)
- File link: https://reports-public.ieso.ca/public/Demand/PUB_Demand.csv
- Format: CSV, 3 description lines (starting with \\) before the column names
- Access: public, no login
- Coverage of this file: current calendar year only (2026-01-01 onward). Earlier years come from the 2002-present range
- Columns:

  | name | type | meaning | unit |
  | --- | --- | --- | --- |
  | Date | text YYYY-MM-DD | Calendar date | none |
  | Hour | integer 1-24 | Hour of the day, "hour ending" numbering | none |
  | Market Demand | integer | Ontario demand plus exports | MW (likely) |
  | Ontario Demand | integer | Demand within Ontario | MW (likely) |

- Time convention: hour ending, fixed EST (UTC-5) all year, no daylight saving
- Evidence: every complete day has 24 rows, including 2026-03-08 and 2026-11-01; the file's maximum (2026-07-14, Hour 17, 25,646) and second peak (2026-07-02, Hour 18, 24,734) match IESO's published peak table labelled "Hour Ending (EST)"
- Rows per complete day: 24. The latest day is partial
- Missing values: none found in 7,753 rows (checked 2026-11-22)
- Update behaviour: the file grows as new hours are published. Created-at line observed: ___
- Revisions: two downloads 6 days apart shared 7,753 rows and 1 Ontario Demand value differed (Date ___, Hour ___). Market Demand differences: ___
- Known quirks: description lines end with commas; first column is text
- Terms of use: to check
- Verified on: 2026-11-26