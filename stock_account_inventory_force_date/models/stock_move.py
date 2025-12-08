# Copyright 2019 Eficent Business and IT Consulting Services, S.L.
# Copyright 2019 Aleph Objects, Inc.
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl).

from odoo import _, models
from odoo.exceptions import ValidationError


# TODO: stock.price.history replaced by  product.price.history
# when create adjustment -> create stock move -> svl
class StockMove(models.Model):
    _inherit = "stock.move"

    def _get_valued_quantity(self):
        valued_move_lines = self.env["stock.move.line"]
        if self._is_in():
            valued_move_lines = self.move_line_ids.filtered(
                lambda ml: not ml.location_id._should_be_valued()
                and ml.location_dest_id._should_be_valued()
                and not ml.owner_id
            )
        elif self._is_out():
            valued_move_lines = self.move_line_ids.filtered(
                lambda ml: ml.location_id._should_be_valued()
                and not ml.location_dest_id._should_be_valued()
                and not ml.owner_id
            )
        valued_quantity = 0
        for valued_move_line in valued_move_lines:
            valued_quantity += valued_move_line.product_uom_id._compute_quantity(
                valued_move_line.qty_done, self.product_id.uom_id
            )
        return valued_quantity

    # NOTE: check _account_entry_move
    def _prepare_move_price_history(self, history, diff):
        valued_quantity = self._get_valued_quantity()
        account_id = self.company_id.standard_cost_change_account_id.id
        if not account_id:
            raise ValidationError(
                _(
                    "Please define a Standard Cost Change Offsetting Account "
                    "in the company settings."
                )
            )
        # Accounting Entries
        product = self.product_id
        product_accounts = product.product_tmpl_id.get_product_accounts()
        if diff * valued_quantity < 0:
            debit_account_id = account_id
            credit_account_id = product_accounts["stock_valuation"].id
        else:
            debit_account_id = product_accounts["stock_valuation"].id
            credit_account_id = account_id
        description = _("Standard Price revalued for %s from %s") % (
            self.product_id.display_name,
            self.inventory_id.name,
        )
        move_vals = {
            "journal_id": product_accounts["stock_journal"].id,
            "company_id": self.company_id.id,
            "date": history.datetime,
            "stock_move_id": self.id,
            "line_ids": [
                (
                    0,
                    0,
                    {
                        "name": description,
                        "account_id": debit_account_id,
                        "debit": abs(diff * valued_quantity),
                        "credit": 0,
                        "product_id": self.product_id.id,
                    },
                ),
                (
                    0,
                    0,
                    {
                        "name": description,
                        "account_id": credit_account_id,
                        "debit": 0,
                        "credit": abs(diff * valued_quantity),
                        "product_id": self.product_id.id,
                    },
                ),
            ],
        }
        return move_vals

    # FIXME: checking aml take the date from: elif svl.account_move_line_id: date = svl.account_move_line_id.date
    def _create_accounting_valuation_entries(self, history, old_cost):
        diff = history.cost - old_cost
        if not diff:
            return
        am_vals = self._prepare_acc_valuation_vals(history, diff)
        if am_vals:
            account_moves = self.env["account.move"].sudo().create(am_vals)
            account_moves._post()

    # FIXME: consider to modify is_in, is_out to skip create stock valuation
    def _replay_svl_moves(self, forced_inventory_date):
        recs = self.env["stock.valuation.layer"].search(
            [
                ("product_id", "=", self.product_id.id),
                ("company_id", "=", self.company_id.id),
                ("datetime", ">", forced_inventory_date),
            ],
            order="datetime asc",
        )
        old_cost = self.price_unit
        # create
        # for rec in recs:
        # recs._validate_accounting_entries()
        # recs._validate_analytic_accounting_entries()
        # self._create_accounting_valuation_entries(rec, old_cost)
        # old_cost = rec.cost

    def _action_done(self):
        moves = super()._action_done()
        forced_inventory_date = self.env.context.get("forced_inventory_date", False)
        if forced_inventory_date:
            moves.write({"date": forced_inventory_date})
            moves.move_line_ids.write({"date": forced_inventory_date})
            for move in moves.filtered(
                lambda m: m.product_id.valuation == "real_time"
                and (
                    m._is_in()
                    or m._is_out()
                    or m._is_dropshipped()
                    or m._is_dropshipped_returned()
                )
            ):
                move._replay_svl_moves(forced_inventory_date)
        return moves
