import csv
import math
from pathlib import Path


def load_customers(csv_path):
    """Read customer records and convert the CSV strings to usable values."""
    # Collect one dictionary per customer. The required names are the CSV column headers.
    customers = []
    required = {"subscription_months", "monthly_spending", "canceled"}

    # Let the CSV reader handle line endings. utf-8-sig also accepts a UTF-8 file marker.
    with open(csv_path, newline="", encoding="utf-8-sig") as csv_file:
        # Use the headers as keys so each value can be looked up by column name.
        reader = csv.DictReader(csv_file)
        # An empty file has no headers. Use [] so it fails the same required-column check.
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("CSV needs subscription_months, monthly_spending, and canceled.")

        # Read one customer at a time. CSV values start out as text.
        for row in reader:
            try:
                #cleaning data
                # Months are whole numbers. Spending can include cents.
                months = int(row["subscription_months"])
                spending = float(row["monthly_spending"])
                # Strip spaces and use lowercase so " YES " becomes "yes".
                status = row["canceled"].strip().lower()
            # If a value is missing or cannot be converted, report its line in the file.
            except (TypeError, ValueError, AttributeError) as error:
                raise ValueError(f"Invalid customer data on CSV line {reader.line_num}.") from error

            # Reject negative values and spending such as infinity or NaN.
            if months < 0 or not math.isfinite(spending) or spending < 0:
                raise ValueError(f"Invalid months or spending on CSV line {reader.line_num}.")
            # Is the answer valid? Both "yes" and "no" pass. "maybe" stops here.
            if status not in ("yes", "no"):
                raise ValueError(f"Expected yes or no on CSV line {reader.line_num}.")

            # Save this customer. The next row will add another dictionary to the list.
            customers.append({
                "subscription_months": months,
                "monthly_spending": spending,
                # Did this customer cancel? == compares: "yes" gives True, "no" gives False.
                "canceled": status == "yes",
            })

    # The loop has finished, so return the full list.
    return customers


def calculate_churn(customers):
    """Return the percentage that canceled, or None if the group is empty."""
    if len(customers) == 0:
        return None

    canceled_count = 0
    for customer in customers:
        # Count only True ("yes" in the CSV). False ("no") skips the increment.
        if customer["canceled"]:
            canceled_count += 1

    return 100 * canceled_count / len(customers)


def compare_groups(customers, field, cutoff, lower_label, upper_label):
    """Split records at a cutoff and calculate each group's size and churn."""
    groups = {lower_label: [], upper_label: []}
    for customer in customers:
        if customer[field] < cutoff:
            groups[lower_label].append(customer)
        else:
            groups[upper_label].append(customer)

    results = {}
    for label, members in groups.items():
        # Each group name gets its own entry holding that group's count and churn rate.
        results[label] = {"count": len(members), "rate": calculate_churn(members)}

    return results


def identify_pattern(groups):
    """Describe the comparison when both groups have data."""
    # Unpack the two group names in insertion order. Their rates are looked up below.
    first, second = groups
    first_rate = groups[first]["rate"]
    second_rate = groups[second]["rate"]

    if first_rate is None or second_rate is None:
        return "Both groups need customers for a comparison."
    if first_rate == second_rate:
        return "Both groups have the same churn rate."
    if first_rate > second_rate:
        return f"Higher churn in this sample: {first}."
    return f"Higher churn in this sample: {second}."


def print_summary(customers):
    """Print overall churn and two comparisons."""   # should include teh two groups of customers based off months
    print("Customer Churn Analyzer")
    print(f"Customers: {len(customers)}")
    # Use every customer for the overall rate. An empty list has no rate to print.
    overall = calculate_churn(customers)  
    if overall is None:
        print("Overall churn: unavailable (no customer records).")
        return

    print(f"Overall churn: {overall:.1f}%")
    # Each report heading maps to the two group results calculated for that topic.
    comparisons = {
        "Subscription length": compare_groups(
            customers, "subscription_months", 12, "Under 12 months", "12 months or more"
        ),
        "Monthly spending": compare_groups(
            customers, "monthly_spending", 50, "Under $50", "$50 or more"
        ),
    }

    # Outer loop: print one heading, such as Subscription length.
    for title, groups in comparisons.items():
        print(f"\n{title}")
        # Inner loop: print one row for each group under this heading.
        for label, result in groups.items():
            rate = result["rate"]
            if rate is None:
                rate_text = "unavailable"
            else:
                # Show one decimal place in the report, for example 83.3%.
                rate_text = f"{rate:.1f}%"
            print(f"  {label}: {rate_text} ({result['count']} customers)")
        # Outside the inner loop: print one finding after both group rows.
        print(f"  {identify_pattern(groups)}")


def main():
    """Load the CSV from the script's folder and print the report."""
    csv_path = Path(__file__).with_name("customers.csv")
    try:
        customers = load_customers(csv_path)
    except (OSError, ValueError, csv.Error) as error:
        print(f"Could not read customer data: {error}")
        return 1

    print_summary(customers)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
