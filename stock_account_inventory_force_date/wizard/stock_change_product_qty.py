# Part of Odoo. See LICENSE file for full copyright and licensing details.

from odoo import fields, models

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
