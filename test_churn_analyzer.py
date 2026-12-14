import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from churn_analyzer import (
    calculate_churn, compare_groups, identify_pattern, load_customers, main, print_summary,
)


CODE_DIR = Path(__file__).resolve().parent


class ChurnAnalyzerTests(unittest.TestCase):
    def test_load_customers(self):
        # The sample CSV has 12 rows. Its first row should become 2 months, $25, and True. the
        # fifth says no, so it should store False.
        customers = load_customers(CODE_DIR / "customers.csv")
        self.assertEqual(len(customers), 12)
        self.assertEqual(customers[0], {
            "subscription_months": 2, "monthly_spending": 25.0, "canceled": True,
        })
        self.assertIs(customers[4]["canceled"], False)

    def test_invalid_csv(self):
        # Line 2 says "maybe". Only yes and no are valid, so the loader should report an error
        # naming that line.
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "customers.csv"
            path.write_text("subscription_months,monthly_spending,canceled\n2,20,maybe\n")
            with self.assertRaisesRegex(ValueError, "CSV line 2"):
                load_customers(path)

    def test_calculate_churn(self):
        # One cancellation among two customers gives 50%. A single no gives 0%, a single yes
        # gives 100%, and an empty list has no rate.
        self.assertEqual(calculate_churn([{"canceled": True}, {"canceled": False}]), 50)
        self.assertEqual(calculate_churn([{"canceled": False}]), 0)
        self.assertEqual(calculate_churn([{"canceled": True}]), 100)
        self.assertIsNone(calculate_churn([]))

    def test_compare_groups(self):
        # Count cancellations by hand: 5 of 6 below 12 months, 1 of 6 at or above. 2 of 5 below
        # $50, 4 of 7 at or above.
        customers = load_customers(CODE_DIR / "customers.csv")
        months = compare_groups(customers, "subscription_months", 12, "short", "long")
        spending = compare_groups(customers, "monthly_spending", 50, "low", "high")
        self.assertEqual(months["short"]["count"], 6)
        self.assertEqual(months["long"]["count"], 6)
        self.assertAlmostEqual(months["short"]["rate"], 100 * 5 / 6)
        self.assertAlmostEqual(months["long"]["rate"], 100 / 6)
        self.assertEqual(spending["low"], {"count": 5, "rate": 40})
        self.assertAlmostEqual(spending["high"]["rate"], 100 * 4 / 7)
        self.assertEqual(spending["high"]["count"], 7)

    def test_identify_pattern(self):
        # Start with rates of 50 and 25, then change the second rate. Expect the first group,
        # the second group, a tie, and finally a missing-data message.
        groups = {"first": {"rate": 50}, "second": {"rate": 25}}
        self.assertIn("first", identify_pattern(groups))
        groups["second"]["rate"] = 75
        self.assertIn("second", identify_pattern(groups))
        groups["second"]["rate"] = 50
        self.assertIn("same churn rate", identify_pattern(groups))
        groups["second"]["rate"] = None
        self.assertIn("need customers", identify_pattern(groups))

    def test_print_summary_empty(self):
        # Give the summary an empty list and capture its printed text. With zero customers, the
        # report should say the rate is unavailable.
        output = io.StringIO()
        with redirect_stdout(output):
            print_summary([])
        self.assertIn("unavailable (no customer records)", output.getvalue())

    def test_main_handles_missing_csv(self):
        # Simulate a missing CSV. main should print a read error and return 1, the program's
        # failure code.
        with patch("churn_analyzer.load_customers", side_effect=FileNotFoundError):
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(), 1)
        self.assertIn("Could not read customer data", output.getvalue())

    def test_whole_program_from_another_folder(self):
        # Launch the script from a different folder. It should find its CSV and print the
        # expected counts, rates, and higher-churn groups.
        script = CODE_DIR / "churn_analyzer.py"
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, str(script)], cwd=directory,
                capture_output=True, text=True, check=True,
            )
        for expected in (
            "Customers: 12", "Overall churn: 50.0%",
            "Under 12 months: 83.3% (6 customers)",
            "12 months or more: 16.7% (6 customers)",
            "Under $50: 40.0% (5 customers)", "$50 or more: 57.1% (7 customers)",
            "Higher churn in this sample: Under 12 months.",
            "Higher churn in this sample: $50 or more.",
        ):
            self.assertIn(expected, result.stdout)


if __name__ == "__main__":
    unittest.main()
