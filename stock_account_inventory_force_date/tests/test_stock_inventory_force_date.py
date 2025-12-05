# Copyright 2019 Eficent Business and IT Consulting Services, S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo.tools import float_round

from odoo.addons.stock_account.tests.test_stockvaluationlayer import (
    TestStockValuationCommon,
)


class TestStockInventoryForceDate(TestStockValuationCommon):
    def test_01(self):
        """Tests if creating inventory adjustments in the past produce correct
        results forward in history.
        """
        # Create a fake history of changes to the standard price

        # Create Inventory adjustment for past date
        to_date = "2013-02-01 00:00:00"
        inventory = self.env["stock.quant"].create(
            {
                "location_id": self.stock_location.id,
                "product_id": self.product1.id,
                "inventory_quantity": 10,
                "force_inventory_date": True,
                "date": to_date,
                "accounting_date": to_date,
            }
        )
        inventory.action_validate()

        # Check that the stock valuation is correct
        inventory_valuation = 1
        # Check that the accounting valuation for this product is correct
        accounting_valuation = sum(
            self.env["account.move.line"]
            .search(
                [
                    ("account_id", "=", self.stock_valuation_account.id),
                    ("product_id", "=", self.product1.id),
                    ("date", "<=", "2013-04-01"),
                ]
            )
            .mapped("balance")
        )
        self.assertEqual(inventory_valuation, accounting_valuation)
        self.assertEqual(inventory_valuation, 100.00)

        # Check in 2014
        to_date = "2014-02-01 00:00:00"
        # Check that the stock valuation is correct
        price_used = self.product1.get_history_price(
            self.env.user.company_id.id,
            date=to_date,
        )
        qty_available = self.product1.with_context(
            company_owned=True, owner_id=False, to_date=to_date
        ).qty_available
        value = price_used * qty_available
        round_curr = self.env.user.company_id.currency_id.rounding
        inventory_valuation = float_round(value, precision_rounding=round_curr)
        # Check that the accounting valuation for this product is correct
        accounting_valuation = sum(
            self.env["account.move.line"]
            .search(
                [
                    ("account_id", "=", self.stock_valuation_account.id),
                    ("product_id", "=", self.product1.id),
                    ("date", "<=", "2014-04-01"),
                ]
            )
            .mapped("balance")
        )
        self.assertEqual(inventory_valuation, accounting_valuation)
        self.assertEqual(inventory_valuation, 50.00)
        # Check that the current quantity available is 1
        qty_available = self.product1.with_context(
            company_owned=True, owner_id=False
        ).qty_available
        self.assertEqual(qty_available, 1.00)
        # Check in 2015
        to_date = "2015-02-01 00:00:00"
        # Check that the stock valuation is correct
        price_used = self.product1.get_history_price(
            self.env.user.company_id.id,
            date=to_date,
        )
        qty_available = self.product1.with_context(
            company_owned=True, owner_id=False, to_date=to_date
        ).qty_available
        value = price_used * qty_available
        round_curr = self.env.user.company_id.currency_id.rounding
        inventory_valuation = float_round(value, precision_rounding=round_curr)
        # Check that the accounting valuation for this product is correct
        accounting_valuation = sum(
            self.env["account.move.line"]
            .search(
                [
                    ("account_id", "=", self.stock_valuation_account.id),
                    ("product_id", "=", self.product1.id),
                    ("date", "<=", "2015-04-01"),
                ]
            )
            .mapped("balance")
        )
        self.assertEqual(inventory_valuation, accounting_valuation)
        self.assertEqual(inventory_valuation, 25.00)
        # Check that the stock move line has the correct date
        ml = self.env["stock.move.line"].search(
            [
                ("product_id", "=", self.product1.id),
                ("date", "=", "2013-02-01 00:00:00"),
            ]
        )
        self.assertEqual(len(ml), 1)
