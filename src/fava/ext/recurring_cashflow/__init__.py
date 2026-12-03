"""Recurring transaction templates and cashflow forecasts for Fava."""

from __future__ import annotations

import json
import re
import uuid
from calendar import monthrange
from datetime import date
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from typing import TYPE_CHECKING

from flask import redirect
from flask import request
from flask.wrappers import Response

from fava.beans.abc import Transaction
from fava.ext import FavaExtensionBase
from fava.ext import extension_endpoint

if TYPE_CHECKING:  # pragma: no cover
    from collections.abc import Sequence


_FREQUENCIES = {
    "weekly": ("days", 7),
    "biweekly": ("days", 14),
    "monthly": ("months", 1),
    "bimonthly": ("months", 2),
    "quarterly": ("months", 3),
    "semiannual": ("months", 6),
    "annual": ("months", 12),
    "yearly": ("months", 12),
}
_CREDIT_CARD_NAME = re.compile(r"credit.?card|visa|mastercard|amex|discover|(^|:)cc($|:)")


def _next_occurrence(day: date, frequency: str, anchor_day: int) -> date:
    """Return the next schedule date, clamping month-end dates as needed."""
    unit, amount = _FREQUENCIES[frequency]
    if unit == "days":
        return day + timedelta(days=amount)
    month_index = day.year * 12 + day.month - 1 + amount
    year, month = divmod(month_index, 12)
    month += 1
    return date(year, month, min(anchor_day, monthrange(year, month)[1]))


class RecurringCashflow(FavaExtensionBase):
    """Manage recurring transaction templates and view a projected balance."""

    report_title = "Forecasting"
    has_js_module = True

    @property
    def _rules_path(self) -> Path:
        return (
            Path(self.ledger.beancount_file_path).resolve().parent
            / "fava-recurring-transactions.json"
        )

    def recurring_transactions(self) -> list[dict[str, object]]:
        """Return saved recurring transaction rules."""
        try:
            rules = json.loads(self._rules_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        if not isinstance(rules, list):
            raise ValueError("The recurring transaction file must contain a JSON list.")
        return [rule for rule in rules if isinstance(rule, dict)]

    def recurring_transactions_for(self, account: str) -> list[dict[str, object]]:
        """Return templates that use the selected payment account."""
        matching = []
        for rule in self.recurring_transactions():
            payment_account = rule.get("account")
            if not payment_account:
                postings = rule.get("postings", [])
                if isinstance(postings, list) and postings and isinstance(postings[0], dict):
                    payment_account = postings[0].get("account")
            if payment_account == account:
                matching.append(rule)
        return matching

    def editing_rule(self) -> dict[str, object] | None:
        """Get a normalized rule selected for editing, if any."""
        identifier = request.args.get("edit", "")
        if not identifier:
            return None
        rule = next((item for item in self.recurring_transactions() if item.get("id") == identifier), None)
        if rule is None:
            return None
        postings = rule.get("postings", [])
        if not isinstance(postings, list):
            return None
        payment_account = str(rule.get("account", ""))
        category_account = str(rule.get("category_account", ""))
        amount = rule.get("amount", "")
        currency = self.currencies()[0]
        if not payment_account or not category_account:
            try:
                payment, category = postings[:2]
                payment_account = str(payment["account"])
                category_account = str(category["account"])
                amount = abs(Decimal(str(payment["amount"])))
                currency = str(payment["currency"])
            except (IndexError, KeyError, TypeError, ValueError):
                return None
        transaction_type = str(rule.get("transaction_type", ""))
        if transaction_type not in {"expense", "income"}:
            transaction_type = "income" if Decimal(str(amount)) < 0 else "expense"
        return {
            **rule,
            "account": payment_account,
            "category_account": category_account,
            "amount": str(abs(Decimal(str(amount)))),
            "currency": currency,
            "transaction_type": transaction_type,
            "description": str(rule.get("description", rule.get("narration", ""))),
        }

    def accounts(self) -> Sequence[str]:
        """Return ledger accounts for the forecast account selector."""
        return sorted(self.ledger.accounts)

    def payment_accounts(self) -> Sequence[str]:
        """Return asset accounts and explicitly identifiable credit-card accounts."""
        assets_root, liabilities_root, _equity, _income, _expenses = self.ledger.root_accounts
        accounts = []
        for account, details in self.ledger.accounts.items():
            if account == assets_root or account.startswith(f"{assets_root}:"):
                accounts.append(account)
                continue
            if not (account == liabilities_root or account.startswith(f"{liabilities_root}:")):
                continue
            account_type = details.meta.get("fava-recurring-account-type", "")
            if account_type == "credit-card" or _CREDIT_CARD_NAME.search(account.lower()):
                accounts.append(account)
        return sorted(accounts)

    def expense_accounts(self) -> Sequence[str]:
        """Return accounts under the configured expenses root."""
        _assets, _liabilities, _equity, _income, root = self.ledger.root_accounts
        return sorted(account for account in self.ledger.accounts if account == root or account.startswith(f"{root}:"))

    def income_accounts(self) -> Sequence[str]:
        """Return accounts under the configured income root."""
        _assets, _liabilities, _equity, root, _expenses = self.ledger.root_accounts
        return sorted(account for account in self.ledger.accounts if account == root or account.startswith(f"{root}:"))

    def currencies(self) -> Sequence[str]:
        """Return the ledger's configured operating currencies."""
        return self.ledger.options["operating_currency"]

    def forecast(
        self,
        account: str,
        currency: str,
        months: int = 12,
        *,
        today: date | None = None,
    ) -> list[dict[str, object]]:
        """Project selected account's balance from its current ledger balance."""
        today = today or date.today()
        months = min(max(months, 1), 24)
        end_month = today.month - 1 + months
        end_date = date(today.year + end_month // 12, end_month % 12 + 1,
                        min(today.day, monthrange(today.year + end_month // 12, end_month % 12 + 1)[1]))
        balance = Decimal()
        for entry in self.ledger.all_entries:
            if isinstance(entry, Transaction) and entry.date <= today:
                for posting in entry.postings:
                    if posting.account == account and posting.units.currency == currency:
                        balance += posting.units.number

        events: list[tuple[date, str, Decimal]] = []
        for rule in self.recurring_transactions():
            frequency = str(rule.get("frequency", ""))
            if frequency not in _FREQUENCIES:
                continue
            try:
                start = date.fromisoformat(str(rule["start_date"]))
                stop = date.fromisoformat(str(rule["end_date"])) if rule.get("end_date") else None
                postings = rule["postings"]
                if not isinstance(postings, list):
                    continue
                amount = sum((Decimal(str(posting["amount"])) for posting in postings
                              if posting["account"] == account and posting["currency"] == currency), Decimal())
            except (KeyError, TypeError, ValueError):
                continue
            occurrence = start
            while occurrence < today:
                occurrence = _next_occurrence(occurrence, frequency, start.day)
            while occurrence <= end_date and (stop is None or occurrence <= stop):
                if amount:
                    events.append((occurrence, str(rule.get("narration", "Recurring transaction")), amount))
                occurrence = _next_occurrence(occurrence, frequency, start.day)

        rows: list[dict[str, object]] = [{"date": today, "narration": "Current balance", "amount": Decimal(), "balance": balance, "transactions": []}]
        grouped_events: dict[date, list[tuple[str, Decimal]]] = {}
        for event_date, narration, amount in events:
            grouped_events.setdefault(event_date, []).append((narration, amount))
        for event_date in sorted(grouped_events):
            day_events = grouped_events[event_date]
            day_amount = sum((amount for _narration, amount in day_events), Decimal())
            balance += day_amount
            transactions = [
                {"narration": narration, "amount": amount}
                for narration, amount in day_events
            ]
            rows.append({
                "date": event_date,
                "narration": "; ".join(narration for narration, _amount in day_events),
                "amount": day_amount,
                "balance": balance,
                "transactions": transactions,
            })
        return rows

    def forecast_chart(self, rows: list[dict[str, object]], currency: str) -> list[dict[str, object]]:
        """Return projected balances in Fava's line-chart format."""
        return [{"type": "balances", "label": f"Projected balance ({currency})",
                 "key": "recurring_cashflow_projection",
                 "data": [{"date": row["date"], "balance": {currency: row["balance"]}} for row in rows]}]

    @extension_endpoint(methods=["POST"])
    def add(self) -> Response:
        """Create or update a recurring transaction template."""
        try:
            identifier = request.form.get("id", "").strip()
            account = request.form.get("account", "")
            category_account = request.form.get("category_account", "")
            transaction_type = request.form.get("transaction_type", "")
            description = request.form.get("description", "").strip()
            frequency = request.form.get("frequency", "")
            amount = Decimal(request.form.get("amount", ""))
            start = date.fromisoformat(request.form.get("start_date", ""))
            end_text = request.form.get("end_date", "").strip()
            end = date.fromisoformat(end_text) if end_text else None
            if not description:
                raise ValueError("Description is required.")
            if account not in self.payment_accounts():
                raise ValueError("Choose an asset or credit-card account from the list.")
            if transaction_type == "expense":
                valid_categories, payment_amount, category_amount = self.expense_accounts(), -amount, amount
            elif transaction_type == "income":
                valid_categories, payment_amount, category_amount = self.income_accounts(), amount, -amount
            else:
                raise ValueError("Choose expense or income.")
            if category_account not in valid_categories:
                raise ValueError("Choose an account matching the selected transaction type.")
            if frequency not in _FREQUENCIES:
                raise ValueError("Choose a supported frequency.")
            if not amount.is_finite() or amount <= 0:
                raise ValueError("Amount must be a positive number.")
            if end is not None and end < start:
                raise ValueError("The end date must be on or after the start date.")
            currency = self.currencies()[0]
            rule = {
                "id": identifier or uuid.uuid4().hex,
                "name": description,
                "description": description,
                "narration": description,
                "account": account,
                "category_account": category_account,
                "amount": str(amount),
                "currency": currency,
                "transaction_type": transaction_type,
                "frequency": frequency,
                "start_date": start.isoformat(),
                "end_date": end.isoformat() if end else "",
                "postings": [
                    {"account": account, "amount": str(payment_amount), "currency": currency},
                    {"account": category_account, "amount": str(category_amount), "currency": currency},
                ],
            }
            rules = self.recurring_transactions()
            if identifier:
                for index, existing in enumerate(rules):
                    if existing.get("id") == identifier:
                        rules[index] = rule
                        break
                else:
                    raise ValueError("The recurring transaction to edit no longer exists.")
            else:
                rules.append(rule)
            self._rules_path.write_text(json.dumps(rules, indent=2) + "\n", encoding="utf-8")
        except (IndexError, OSError, ValueError) as error:
            return Response(str(error), status=400, mimetype="text/plain")
        return redirect(request.referrer or "..")

    @extension_endpoint(methods=["POST"])
    def delete(self) -> Response:
        """Delete a recurring transaction template by its generated identifier."""
        try:
            identifier = request.form.get("id", "")
            rules = self.recurring_transactions()
            updated = [rule for rule in rules if rule.get("id") != identifier]
            self._rules_path.write_text(json.dumps(updated, indent=2) + "\n", encoding="utf-8")
        except (AttributeError, OSError, ValueError) as error:
            return Response(str(error), status=400, mimetype="text/plain")
        return redirect(request.referrer or "..")
