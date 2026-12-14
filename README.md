# Customer Churn Analyzer

A Python command-line project I built as my final project for Carnegie Mellon University's 15-110 (Principles of Computing) course. The goal was to turn a CSV of subscription records into a short report that shows how often customers canceled and how churn varied across groups.

## What it does

- Reads subscription length, monthly spending, and cancellation status from a CSV.
- Calculates the percentage of customers who canceled.
- Compares customers subscribed for under 12 months with those subscribed for 12 months or more.
- Compares customers spending under $50 per month with those spending $50 or more.
- Prints each group's churn rate and customer count.

## Run locally

Requires Python 3. The analyzer uses the standard library.

```sh
python churn_analyzer.py
```

The script reads `customers.csv` from the same folder. The included dataset contains 12 synthetic records. In this sample, 6 of 12 customers canceled (50.0%). Churn was 83.3% among customers subscribed for under 12 months and 16.7% among those subscribed for at least 12 months. These results illustrate the tool's output on synthetic data.

## Future work

I plan to build on the course project through future commits. Such as adding an ML prorgam or component to this project that could help estimate which active customers might be likely to cancel. Using public availbe customer data to train the model will be useful rather than just generating data to use. I'd like to make the comparison thresholds configurable, let users choose an input CSV, and add charts for the group comparisons.
