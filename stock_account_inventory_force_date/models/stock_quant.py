# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import api, fields, models
from odoo.tools.float_utils import float_compare
from odoo.tools.misc import groupby

# FIXME: change accounting_date based on inventory_date
# FIXME: For inventories with `force_inventory_date` we only allow to
# change `date` if they are in draft and not being confirmed.
# FIXME: It is not possible to force an inventory adjustment to " "a date before %s" % lock_date


class StockQuant(models.Model):
    _inherit = "stock.quant"

    force_inventory_date = fields.Boolean(
        help="Force the inventory moves and accounting entries to a given date"
        "in the past.",
    )

    @api.model
    def _get_inventory_fields_write(self):
        res = super()._get_inventory_fields_write()
        res.append("force_inventory_date")
        return res

    def _get_inventory_move_values(
        self,
        qty,
        location_id,
        location_dest_id,
        package_id=False,
        package_dest_id=False,
    ):
        res = super()._get_inventory_move_values(
            qty,
            location_id,
            location_dest_id,
            package_id=package_id,
            package_dest_id=package_dest_id,
        )
        if self.force_inventory_date:
            if (
                float_compare(
                    self.inventory_quantity,
                    0,
                    precision_rounding=self.product_uom_id.rounding,
                )
                > 0
            ):
                res["product_uom_qty"] = self.inventory_quantity
                res["move_line_ids"][0][2]["quantity"] = self.inventory_quantity

                res["location_id"] = self.product_id.with_company(
                    self.company_id
                ).property_stock_inventory.id
                res["move_line_ids"][0][2]["location_id"] = (
                    self.product_id.with_company(
                        self.company_id
                    ).property_stock_inventory.id
                )

                res["location_dest_id"] = self.location_id.id
                res["move_line_ids"][0][2]["location_dest_id"] = self.location_id.id
            else:
                res["product_uom_qty"] = -self.inventory_quantity
                res["move_line_ids"][0][2]["quantity"] = -self.inventory_quantity

                res["location_id"] = self.location_id.id
                res["move_line_ids"][0][2]["location_id"] = self.location_id.id

                res["location_dest_id"] = self.product_id.with_company(
                    self.company_id
                ).property_stock_inventory.id
                res["move_line_ids"][0][2]["location_dest_id"] = (
                    self.product_id.with_company(
                        self.company_id
                    ).property_stock_inventory.id
                )
        return res

    def _apply_inventory(self):
        for inventory_date, inventory_ids in groupby(
            self, key=lambda q: q.inventory_date
        ):
            inventories = self.env["stock.quant"].concat(*inventory_ids)
            if inventory_date:
                super(
                    StockQuant,
                    inventories.with_context(forced_inventory_date=inventory_date),
                )._apply_inventory()
                inventories.force_inventory_date = False
            else:
                super(StockQuant, inventories)._apply_inventory()
