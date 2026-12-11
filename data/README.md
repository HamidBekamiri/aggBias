# Supplied US input-output data

`US_IO_2025_71.csv` was extracted from rows 8–78 of the `71 industries` sheet
in the user-supplied `US_IO_table_2025.xlsx`. The dataset is identified in the
supplied material as a 2025 US domestic input-output table in billions of USD.
No independent verification of the original statistical source was performed.

- 71 industry rows; `Sector` identifies the industry and `Description` names it.
- The next 71 columns are intermediate flows; rows supply to column industries.
  Column codes match the row codes in exactly the same order.
- Five final-demand components follow: household consumption, private
  investment, exports, government purchases, and an accounting adjustment.
- `Total output` is retained from the workbook for comparison. The model
  reconstructs output as intermediate row sales plus all five final-demand
  components. With the rounded supplied values, the largest difference from
  reported output is 0.7 billion USD.
- Imported inputs and value-added rows are excluded from domestic intermediate
  flows. Values were supplied rounded to one decimal place.

The CSV is preserved without edits. SHA-256:
`22d3a4cda1878fc41e8b830a7e82b1cd1585233e662a94dc3ff9159caa61ab76`.
Only the extracted CSV is needed by the example. The example uses an illustrative
shock of 1% of government purchases, not a historically estimated shock process.
