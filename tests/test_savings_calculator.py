"""Automated mathematical and compliance verification for LevNytt's consumer profitability calculator.

Runs cleanly with stdlib unittest (`python3 -m unittest tests/test_savings_calculator.py`) or pytest.
"""
from __future__ import annotations

import json
import math
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CALC_JS = ROOT / "assets/js/savings-calculator.js"
CALC_PAGE = ROOT / "finns-det-billigare-alternativ.html"
GUIDE_PAGE = ROOT / "lonar-sig-525-kr-registrering-neolife.html"
PROVIT_PAGE = ROOT / "neolife-pro-vitality.html"
PRICES_JSON = ROOT / "content/products/prices.json"
PRODUCT_DATA_JS = ROOT / "content/products/product-data.js"


def run_calc_batch(cases: list[dict]) -> list[dict]:
    script = (
        f"const calc = require({json.dumps(str(CALC_JS))});"
        f"const cases = {json.dumps(cases)};"
        "console.log(JSON.stringify(cases.map(c => calc.calculateMembershipScenario(c))));"
    )
    out = subprocess.check_output(["node", "-e", script], text=True)
    return json.loads(out)


class TestSavingsCalculator(unittest.TestCase):
    def test_math_identities_across_all_order_modes_and_percentages(self):
        cases = []
        for tier in ("under250", "over250"):
            for pct in (15, 20, 25):
                for orders in (1, 2, 4, 6, 12):
                    for monthly in (0, 200, 350, 500, 1000, 1500, 3000):
                        cases.append({
                            "monthlyPurchase": monthly,
                            "exampleDiscountPct": pct,
                            "annualOrders": orders,
                            "orderTier": tier,
                        })

        results = run_calc_batch(cases)
        self.assertEqual(len(results), 210)

        breakeven_checks = []
        for params, res in zip(cases, results):
            monthly = params["monthlyPurchase"]
            pct = params["exampleDiscountPct"]
            orders = params["annualOrders"]
            tier = params["orderTier"]

            expected_cust_products = monthly * 12
            expected_cust_ship = orders * 60
            expected_dist_ship = orders * (125 if tier == "under250" else 0)
            expected_gross = expected_cust_products * (pct / 100.0)
            expected_ship_savings = expected_cust_ship - expected_dist_ship
            expected_net_y1 = expected_gross + expected_ship_savings - 525
            expected_net_y2 = expected_gross + expected_ship_savings - 500

            self.assertAlmostEqual(res["annualCustomerProducts"], expected_cust_products, places=6)
            self.assertEqual(res["annualCustomerShipping"], expected_cust_ship)
            self.assertEqual(res["annualDistributorShipping"], expected_dist_ship)
            self.assertEqual(res["shippingSavings"], expected_ship_savings)
            self.assertAlmostEqual(res["annualGrossProductSavings"], expected_gross, places=6)
            self.assertAlmostEqual(res["netYear1"], expected_net_y1, places=6)
            self.assertAlmostEqual(res["netRenewal"], expected_net_y2, places=6)
            self.assertAlmostEqual(
                res["annualCustomerTotal"] - res["annualDistributorTotalYear1"],
                res["netYear1"],
                places=6,
            )
            self.assertAlmostEqual(
                res["annualCustomerTotal"] - res["annualDistributorTotalRenewal"],
                res["netRenewal"],
                places=6,
            )
            self.assertAlmostEqual(res["netRenewal"] - res["netYear1"], 25.0, places=6)

            if res["breakEvenMonthlyYear1"] > 0:
                breakeven_checks.append(("netYear1", {
                    "monthlyPurchase": res["breakEvenMonthlyYear1"],
                    "exampleDiscountPct": pct,
                    "annualOrders": orders,
                    "orderTier": tier,
                }))
            if res["breakEvenMonthlyRenewal"] > 0:
                breakeven_checks.append(("netRenewal", {
                    "monthlyPurchase": res["breakEvenMonthlyRenewal"],
                    "exampleDiscountPct": pct,
                    "annualOrders": orders,
                    "orderTier": tier,
                }))

        be_results = run_calc_batch([c[1] for c in breakeven_checks])
        for (field, _), be_res in zip(breakeven_checks, be_results):
            self.assertAlmostEqual(be_res[field], 0.0, places=6)

    def test_concrete_consumer_scenarios_and_honest_verdicts(self):
        scenarios = [
            # 1. Default: 1 000 kr/mån, 20 %, 4 orders/year, under 250 PV
            {"monthlyPurchase": 1000, "exampleDiscountPct": 20, "annualOrders": 4, "orderTier": "under250"},
            # 2. Small frequent buyer: 350 kr/mån, 20 %, 12 orders/year, under 250 PV -> customer cheaper!
            {"monthlyPurchase": 350, "exampleDiscountPct": 20, "annualOrders": 12, "orderTier": "under250"},
            # 3. Borderline year 1 negative / year 2 positive: 320 kr/mån, 20 %, 4 orders/year, under 250 PV
            {"monthlyPurchase": 320, "exampleDiscountPct": 20, "annualOrders": 4, "orderTier": "under250"},
            # 4. Consolidated >= 250 PV orders: 1 500 kr/mån, 20 %, 3 orders/year -> 6 000 kr/order
            {"monthlyPurchase": 1500, "exampleDiscountPct": 20, "annualOrders": 3, "orderTier": "over250"},
            # 5. Implausible >= 250 PV selection: 300 kr/mån across 6 orders -> 600 kr/order
            {"monthlyPurchase": 300, "exampleDiscountPct": 20, "annualOrders": 6, "orderTier": "over250"},
        ]
        s1, s2, s3, s4, s5 = run_calc_batch(scenarios)

        self.assertEqual(s1["annualCustomerTotal"], 12240)
        self.assertEqual(s1["annualDistributorTotalYear1"], 10625)
        self.assertEqual(s1["netYear1"], 1615)
        self.assertEqual(s1["netRenewal"], 1640)
        self.assertEqual(s1["shippingSavings"], -260)
        self.assertEqual(math.ceil(s1["breakEvenMonthlyYear1"]), 328)
        self.assertEqual(math.ceil(s1["breakEvenMonthlyRenewal"]), 317)
        self.assertEqual(s1["verdictType"], "distributor_better")

        self.assertEqual(s2["annualCustomerTotal"], 4920)
        self.assertEqual(s2["annualDistributorTotalYear1"], 5385)
        self.assertEqual(s2["netYear1"], -465)
        self.assertEqual(s2["netRenewal"], -440)
        self.assertEqual(s2["verdictType"], "customer_better")

        self.assertAlmostEqual(s3["netYear1"], -17.0, places=6)
        self.assertAlmostEqual(s3["netRenewal"], 8.0, places=6)
        self.assertEqual(s3["verdictType"], "renewal_only")

        self.assertEqual(s4["annualDistributorShipping"], 0)
        self.assertEqual(s4["shippingSavings"], 180)
        self.assertEqual(s4["netYear1"], 3255)
        self.assertEqual(s4["netRenewal"], 3280)
        self.assertTrue(s4["over250Plausible"])
        self.assertEqual(s4["verdictType"], "distributor_better")

        self.assertEqual(s5["averageOrderCustomerSek"], 600)
        self.assertFalse(s5["over250Plausible"])

    def test_percentage_clamping_and_zero_wholesale_price_leaks(self):
        low, high = run_calc_batch([
            {"monthlyPurchase": 1000, "exampleDiscountPct": 5, "annualOrders": 4, "orderTier": "under250"},
            {"monthlyPurchase": 1000, "exampleDiscountPct": 40, "annualOrders": 4, "orderTier": "under250"},
        ])
        self.assertEqual(low["exampleDiscountPct"], 15)
        self.assertEqual(high["exampleDiscountPct"], 25)

        js_txt = CALC_JS.read_text(encoding="utf-8")
        for forbidden in ("DISCOUNT_RATE", "distributor_price", "217.5", "206.25", "524.7", "Stående order"):
            self.assertNotIn(forbidden, js_txt)

        for data_file in (PRICES_JSON, PRODUCT_DATA_JS):
            txt = data_file.read_text(encoding="utf-8")
            for forbidden in ("distributor_price", "savings_pct", "standing_order_packs", "distr:"):
                self.assertNotIn(forbidden, txt)

    def test_pages_include_vfm_notice_return_rights_and_no_staende_order_dependency(self):
        notice = "Priserna i videon gäller vid inspelningstillfället. För aktuella priser, se"

        calc_html = CALC_PAGE.read_text(encoding="utf-8")
        self.assertEqual(calc_html.count(notice), 2)
        self.assertIn("vfm-homecare-se-subs.mp4", calc_html)
        self.assertIn("vfm-nutrition-se-subs.mp4", calc_html)
        self.assertIn("100 % nöjd-kund-returrätt", calc_html)
        self.assertIn("30 dagars full ångerrätt", calc_html)
        self.assertIn("90 %", calc_html)
        self.assertNotIn("Stående order", calc_html)

        provit_html = PROVIT_PAGE.read_text(encoding="utf-8")
        self.assertIn("vfm-nutrition-se-subs.mp4", provit_html)
        self.assertIn(notice, provit_html)

        guide_html = GUIDE_PAGE.read_text(encoding="utf-8")
        self.assertNotIn("Stående order", guide_html)
        self.assertIn("100 % nöjd-kund-returrätt", guide_html)
        self.assertIn("30 d full ångerrätt", guide_html)
        self.assertIn("328 kr/mån", guide_html)
        self.assertIn("465 kr billigare år 1", guide_html)


if __name__ == "__main__":
    unittest.main()
