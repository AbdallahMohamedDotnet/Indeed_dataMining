# Job vacancies and salaries in Germany

**Data Mining Project · Nahda University**

**Student** Abdallah Mohamed Abdallah  
**Student ID** 231050127

Open Dashboard.html in a browser. It works offline. Select a year to change the headline averages. The charts keep the full period for comparison. Open Presentation.pdf for the talk.

## Filter by job field

Choose **Job field** to switch between Germany and any of 19 NACE sectors. **Year for the averages** updates the headline figures and highlights the matching bars. The sector CSV button downloads all 14 years. Choose **All fields · Germany** for the original national analysis, Indeed tables and pooled models.

Field pay includes part-time employees. Each annual amount equals Eurostat wages and salaries (D11, current million euros) divided by domestic employees (SAL_DC, thousands of people), times 1,000. These national accounts estimates differ from the full-time adjusted national salary. The overall field view averages the 14 annual figures equally. Do not interpret them as advertised salaries. The two new input files come from [Eurostat wages](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_a64?geo=DE&na_item=D11&unit=CP_MEUR&sinceTimePeriod=2012) and [Eurostat employees](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_a64_e?geo=DE&na_item=SAL_DC&unit=THS_PER&sinceTimePeriod=2012).

For each field, analysis.py independently fits KNN and random forest on 43 training cases and evaluates 12 later quarters. The year selector leaves those dates fixed. Pay stays out of forecasting. A one-class training set can only predict its observed class. Compare accuracy with the unchanged-class baseline. Apriori uses 55 transactions per field after removing the constant sector item. It shows up to three rules with the highest lift and a single outcome. See results/field_annual.csv, field_predictions.csv and field_rules.csv for the complete outputs. The presentation describes the original national analysis.

## Start with Docker Compose

Extract the ZIP and start Docker Desktop with Linux containers, or use Docker Engine with a recent Compose v2 plugin. On Windows double-click Start.bat. On macOS use Start.command. Both start the app and open your browser when it is ready.

Alternatively, in the Germany folder run this single command on any platform.

    docker compose up --build --wait

Open http://localhost:8080/ for the dashboard, PDF, results and study guide. The first build needs internet for the Python image and packages. The analysis uses the included data. Each fresh container start runs the analysis and verification before serving the files. It leaves your local files unchanged.

To stop the project run `docker compose down`. To see the logs run `docker compose logs dashboard`. If port 8080 is busy, create a file called .env next to compose.yaml containing `DASHBOARD_PORT=8081` and use http://localhost:8081/.

## Run the analysis without Docker
Use Python 3.11 or 3.12. Extract the ZIP first. In the Germany folder, run

    python -m venv .venv
    source .venv/bin/activate
    python -m pip install -r requirements.txt
    python analysis.py
    python verify.py

On Windows replace the activation command with .venv\Scripts\activate.bat in Command Prompt. The included results require no installation. The script rebuilds the data outputs, charts and HTML. The presentation and the text in template.html describe the supplied snapshot. Update those manually if the inputs or model settings change.

## Sources and units
Eurostat, European Commission. The original two JSON files in data/ preserve the original API responses, including dimension labels and update dates.

- [Quarterly job vacancy statistics](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/jvs_q_nace2?geo=DE&sinceTimePeriod=2012). Germany, all employer sizes, unadjusted. JOBVAC counts open posts. JVR is 100 × vacancies / (occupied posts + vacancies). A–S supplies national totals. Individual sections A through S supply the 19 sectors. Never add overlapping aggregates.
- [Average full-time adjusted salary per employee](https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/nama_10_fte?geo=DE&sinceTimePeriod=2012). Germany, annual EUR, nominal. Eurostat adjusts part-time work to a full-time equivalent. These are employee earnings, not salaries advertised in vacancies.

The sample covers 2012–2025. The vacancy mean uses 56 quarterly stocks. The salary mean gives each of 14 annual estimates equal weight. These are separate national series. The model uses sector vacancy data only, which avoids attaching the same annual salary to every sector or using future annual information.

## Where to find the assessed work
- results/annual.csv and sector_quarters.csv show the two analysis levels. The first quarter of each sector has no preceding observation. The final quarter has no next-quarter target.
- The PNGs show a vacancy bar chart, salary line chart, sector scatter plot and confusion matrices.
- predictions.csv lists test labels and predictions. metrics.json includes precision, recall, F1 and matrices with actual classes as rows and predicted classes as columns, below 3% first.
- transactions.txt, itemsets.csv and rules.csv trace the Apriori calculation. Read Walkthrough.md for worked examples.
- verify.py checks the snapshot, model results, association rules and HTML output.

## Team record
The brief specifies 3–4 students and a deadline of 14 December 2026. Complete this record with actual work and add all participating names to the editable slides. Each person should explain their own contribution and understand the full workflow.

| Student | ID | Contribution |
|---|---|---|
| abdallah mohamed abdallah | 231050127 | |
| | | |
| | | |
| | | |

Random forest is the additional model. Check whether your class already covered it before claiming the bonus.

## Indeed Hiring Lab datasets and references
Both extracts cover Germany in 2021–2025. Indeed Hiring Lab publishes them under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The project filters the original files by country, time and posting type, then computes annual means in results/Indeed_DE_annual.csv.

- [Indeed Hiring Lab, Job Postings Index](https://github.com/hiring-lab/job_postings_tracker/blob/master/DE/aggregate_job_postings_DE.csv) → data/Indeed_DE_postings.csv. 1,826 daily total-posting records. The seasonally adjusted seven-day trailing index equals 100 on 1 February 2020. A value of 119.8 means 19.8% above that baseline.
- [Indeed Hiring Lab, Wage Tracker](https://github.com/hiring-lab/indeed-wage-tracker/blob/main/posted-wage-growth-by-country.csv) → data/Indeed_DE_wages.csv. 60 German monthly records. The analysis averages the posted_wage_growth_yoy fractions within each year and multiplies by 100. This measures growth in advertised wages, not euros per employee.
- The Eurostat data used for the national averages and classification appear in data/*.json and the derived results/annual.csv and results/sector_quarters.csv. Indeed data provide a separate comparison with online job advertisements.
