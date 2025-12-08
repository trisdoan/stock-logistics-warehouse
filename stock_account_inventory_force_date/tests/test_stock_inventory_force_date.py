# Copyright 2019 Eficent Business and IT Consulting Services, S.L.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from datetime import timedelta

from odoo.fields import Datetime

from odoo.addons.stock_account.tests.test_stockvaluation import (
    TestStockValuationBase,
)


class TestStockInventoryForceDate(TestStockValuationBase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()

    def test_01(self):
        """Tests if creating inventory adjustments in the past produce correct
        results forward in history.
        """
        self.product1.categ_id.property_cost_method = "standard"
        self.product1.standard_price = 10.0

        # Create a fake history of changes to the standard price
        now = Datetime.now()
        date1 = now - timedelta(days=7)
        date2 = now - timedelta(days=6)
        date3 = now - timedelta(days=5)
        date4 = now - timedelta(days=4)

        # now - 7days
        move1 = self.env["stock.move"].create(
            {
                "name": "in 10",
                "location_id": self.supplier_location.id,
                "location_dest_id": self.stock_location.id,
                "product_id": self.product1.id,
                "product_uom": self.uom_unit.id,
                "product_uom_qty": 10,
            }
        )
        move1._action_confirm()
        move1._action_assign()
        move1.move_line_ids.quantity = 10
        move1.picked = True
        move1._action_done()
        move1.date = date3
        move1.stock_valuation_layer_ids._write({"create_date": date3})

        # now - 6days
        move2 = self.env["stock.move"].create(
            {
                "name": "in 10",
                "location_id": self.supplier_location.id,
                "location_dest_id": self.stock_location.id,
                "product_id": self.product1.id,
                "product_uom": self.uom_unit.id,
                "product_uom_qty": 20,
            }
        )
        move2._action_confirm()
        move2._action_assign()
        move2.move_line_ids.quantity = 20
        move2.picked = True
        move2._action_done()
        move2.date = date4
        move2.stock_valuation_layer_ids._write({"create_date": date4})

        self.assertEqual(self.product1.quantity_svl, 30)
        self.assertEqual(self.product1.value_svl, 300)

        # Create Inventory adjustment for past date
        inventory = self.env["stock.quant"].create(
            {
                "location_id": self.stock_location.id,
                "product_id": self.product1.id,
                "inventory_quantity": 10,
                "force_inventory_date": True,
                "inventory_date": date2,
                "accounting_date": date1,
            }
        )
        inventory._apply_inventory()

        # Check that the stock valuation is correct
        self.assertEqual(self.product1.quantity_svl, 40)
        self.assertEqual(self.product1.value_svl, 400)

        # Valuation at date
        self.assertEqual(
            self.product1.with_context(to_date=Datetime.to_string(date1)).value_svl, 0
        )
        self.assertEqual(
            self.product1.with_context(to_date=Datetime.to_string(date2)).value_svl, 100
        )
        self.assertEqual(
            self.product1.with_context(to_date=Datetime.to_string(date3)).value_svl, 300
        )
        self.assertEqual(
            self.product1.with_context(to_date=Datetime.to_string(date4)).value_svl, 150
        )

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

        # Check that the stock move line has the correct date
        ml = self.env["stock.move.line"].search(
            [
                ("product_id", "=", self.product1.id),
                ("date", "=", Datetime.to_string(date4)),
            ]
        )
        self.assertEqual(len(ml), 1)
