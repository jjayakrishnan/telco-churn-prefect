# Preprocessing notes

- The raw CSV stores `TotalCharges` as text, so the task converts it to numbers; blank strings become missing values.
- The supplied dataset contains 11 blank `TotalCharges` entries, which are visible as missing after conversion.
- Before filling values, the task logs the columns with missing data and their counts.
- Missing numeric values are filled with that column's median, which is less affected by unusually high or low charges than the mean.
- The task logs the remaining missing-value count after imputation.
- It keeps the cleaned values in their original units and makes a separate normalized copy.
- Min-max normalization scales `tenure`, `MonthlyCharges`, and `TotalCharges` so each column ranges from 0 to 1.
- This makes the three numeric features easier to compare while preserving their relative ordering.
