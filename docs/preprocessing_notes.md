# Preprocessing notes
- The raw CSV stores `TotalCharges` as text; conversion turns blank strings into missing values.
- The full dataset has 11 blank `TotalCharges` entries; the test fixture has one and checks the pre-imputation report.
- The task logs missing-value counts before filling them so the data issue is visible.
- It fills missing numeric values with each column's median, which is less affected by extreme charges than the mean.
- Tests check that the fixture's blank charge receives the median and that no missing values remain afterward.
- The cleaned data keeps its original units; normalization is applied to a separate copy.
- Min-max scaling maps `tenure`, `MonthlyCharges`, and `TotalCharges` to the 0-to-1 range, which makes their scales comparable.
- Ingestion rejects datasets with fewer than 1,000 rows; a test checks this minimum-size rule.
