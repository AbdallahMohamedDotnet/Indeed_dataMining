# Practical demonstration and oral questions

## 1. Explain the research question
Did average vacancies and salaries move together in Germany? Select 2022, then 2025. Vacancies went from 1,825,177 to 1,127,971 and nominal pay from €47,744 to €56,360. Divide each change by its 2022 value to get −38.2% and +18.0%. These observations cannot establish cause or show how much a particular applicant was offered.

## 2. Trace a row
In analysis.py, series reads each Eurostat dimension in order to locate the observation in the JSON table. The code keeps the complete national series separate. Each sector gets a time-ordered table. shift(1) returns the previous rate, diff() subtracts it, and shift(-1) supplies the next rate for labelling only.

For a worked example, a move from 2.6% to 2.9% means a change of +0.3 percentage points. If the next observed rate is 3.1%, the target is high. The 3.1% value never goes into the features. A 3% threshold is an interpretable project choice, not an official shortage definition.

## 3. Explain preprocessing and prediction
There are 19 × 56 = 1,064 observations. Removing 19 unavailable targets leaves 1,045. The first change per sector is unknown. The pipeline learns a median from training data and fills these 19 values. Standardisation prevents larger-scale numeric features from dominating distance. One-hot encoding makes each category a separate yes/no column without inventing an order among sectors.

Split on the date being predicted. KNN finds the seven closest training rows by Euclidean distance. Four votes suffice for a majority. Seven is an odd starting choice, not a tuned optimum. The model stays fixed while each new observed quarter supplies features for the next forecast.

Random forest combines 200 trees, each fitted with a resampled training set and random feature choices. Its 194 correct forecasts beat KNN's 190 and the unchanged-class baseline's 187. The difference is small and only covers one test window.

## 4. Read the confusion matrix
Of 129 actual low quarters, KNN classified 124 correctly and flagged five incorrectly. Of 99 high quarters, it found 66 and missed 33. Accuracy = (124 + 66) / 228 = 83.3%. High-class recall = 66 / 99 = 66.7%. If missing a high quarter is costly, the forest found 84 of 99, but raised more false alarms.

## 5. Demonstrate Apriori
Each transaction contains sector, quarter, current rate class and change direction. The first quarter per sector lacks direction, so Apriori drops it and keeps the final quarter. Unlike KNN it needs no future target. The resulting 1,045 transactions cover 2012 Q2 through 2025 Q4. There are 357 high transactions.

Apriori counts single items and builds larger sets from frequent subsets. A set must occur in at least 4% of baskets (42 here). For every split into antecedent and consequent, the code retains confidence of at least 65% and lift above 1. The rules below describe same-quarter associations.

- Administrative services → high. All 55 eligible quarters met the threshold. Support = 55 / 1,045 = 5.26%. Confidence = 100%. Lift = 1 / (357 / 1,045) = 2.93. This describes the observed period, without guaranteeing future results.
- Construction → high. 51 of 55 quarters qualified. Support = 4.88%, confidence = 92.7%, lift = 2.71. Only four quarters fell below the threshold.
- Hospitality → high. 50 of 55 quarters qualified. Support = 4.78%, confidence = 90.9%, lift = 2.66. Hospitality had a high vacancy rate much more often than the sample overall, even with fewer openings than larger sectors.

## 6. Discuss limitations
Successive observations in one sector are related. These descriptive rules do not prove causation. Inflation, hours, occupation and workforce composition may affect salary comparisons. A useful extension would test several thresholds on earlier validation years, keeping the final test years untouched. A separate dataset with advertised pay and locations would support comparisons between individual job postings.

## 7. Demonstrate an individual field
Switch Job field to Information and communication, then choose 2025. The average was 42,765 vacancies per quarter and about €79,192 annual pay per employee including part-time workers. Scroll to the separate model comparison and the association rules. The model results always cover 2023–2025. Change to Construction to compare sectors, then reset both selectors to the national view and 2012–2025. The sector analysis covers whole industries, not individual developer titles.
