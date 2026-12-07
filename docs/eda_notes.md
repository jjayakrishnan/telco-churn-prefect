# EDA notes (assignment 1.4)

Numbers below come from the pipeline run on the 7,043-row Telco dataset (overall churn rate 26.5%).

## Pearson correlation

Pearson correlation measures how strongly two numeric columns move together in a straight line. It runs from -1 to +1:
the sign gives the direction and the size gives the strength. Here `tenure` against the churn flag (Yes = 1) is -0.35,
so customers with more months on the books tend to churn less. It is a moderate link, not a rule. Correlation only
shows that the two move together, it does not prove that tenure causes the churn.

## Cramer's V

Pearson needs numbers, so it cannot be used on columns such as `Contract` or `PaymentMethod`. Cramer's V is the
equivalent for categories. It takes the chi-square test of a category-vs-churn table and scales it to 0 (no association)
to 1 (perfect association). That lets us rank all the text columns against churn on one scale. The strongest is
`Contract` (0.41), followed by `OnlineSecurity`, `TechSupport` and `InternetService` (about 0.32 to 0.35).

## Binning

Binning turns a continuous number into a few labelled groups. The pipeline cuts `tenure` into 0-12, 13-24, 25-48 and
49-72 months, and splits `MonthlyCharges` into four quartiles (Low to Premium). Groups are easier for the business to read
("customers in their first year") and they smooth out noise in individual values. The cost is that some detail is lost
inside each bin.

## One-hot encoding

Models work on numbers, not text, so a column like `PaymentMethod` has to be converted. One-hot encoding creates one 0/1
column per category (for example `PaymentMethod_Electronic check`). We do not turn the categories into 1, 2, 3, because
that would tell the model that "Mailed check" is somehow bigger than "Bank transfer". The pipeline uses
`drop_first=True`, so one category per column is dropped. It is implied when all the others are 0, which avoids
duplicated information.

## Feature importance

A random forest is trained on the encoded data, and feature importance shows how much each column helped it separate
churners from non-churners. In this run the top features are `TotalCharges`, `MonthlyCharges` and `tenure`, followed by
`InternetService_Fiber optic` and `PaymentMethod_Electronic check`. For the business, it points to where to look first
(pricing, customer age, service type, payment method). Like correlation, it shows what the model relies on, not what
causes churn.

## What the charts tell the business

The churn-by-segment chart (`screenshots/churn_by_segment.png`) shows two clear problem groups. Customers who pay by
electronic check churn at about 45%, against 15-19% for the other three payment methods. Fiber optic customers churn at
about 42%, against 19% for DSL and 7% for customers with no internet service. Both groups are also high in the
Cramer's V and feature-importance results, so the three views agree. The operator should check why fiber and
electronic-check customers leave (price, service quality, or a clunky payment experience), and could move
electronic-check customers to automatic payment, which sits at 15-17% churn. The tenure correlation adds that the
first months are the riskiest, so retention offers are best aimed at new customers.
