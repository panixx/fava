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


_ACCOUNT_RE = re.compile(r"^[A-Z][A-Za-z0-9-]*(?::[A-Z][A-Za-z0-9-]*)*$")
_FREQUENCIES = {"weekly", "monthly", "yearly"}


def _next_occurrence(day: date, frequency: str, anchor_day: int) -> date:
    """Return the next scheduled date, clamping month-end dates as needed."""
    if frequency == "weekly":
        return day + timedelta(days=7)
    if frequency == "monthly":
        year = day.year + (day.month == 12)
        month = day.month % 12 + 1
        return date(year, month, min(anchor_day, monthrange(year, month)[1]))
    year = day.year + 1
    return date(year, day.month, min(anchor_day, monthrange(year, day.month)[1]))


def _parse_postings(value: str) -> list[dict[str, str]]:
    """Parse and validate lines in account | amount | currency format."""
    postings = []
    totals: dict[str, Decimal] = {}
    for number, raw_line in enumerate(value.splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in line.split("|")]
        if len(parts) != 3:
            raise ValueError(f"Posting line {number} must have three | separated fields.")
        account, amount_text, currency = parts
        if not _ACCOUNT_RE.fullmatch(account):
            raise ValueError(f"Invalid account name on posting line {number}.")
        if not re.fullmatch(r"[A-Z][A-Z0-9'._-]*", currency):
            raise ValueError(f"Invalid currency on posting line {number}.")
        try:
            amount = Decimal(amount_text)
        except Exception as error:
            raise ValueError(f"Invalid amount on posting line {number}.") from error
        if not amount.is_finite():
            raise ValueError(f"Invalid amount on posting line {number}.")
        postings.append({"account": account, "amount": str(amount), "currency": currency})
        totals[currency] = totals.get(currency, Decimal()) + amount
    if len(postings) < 2:
        raise ValueError("A recurring transaction needs at least two postings.")
    if any(total != 0 for total in totals.values()):
        raise ValueError("Postings must balance to zero separately for each currency.")
    return postings


class RecurringCashflow(FavaExtensionBase):
    """Manage recurring transaction templates and view a projected balance."""

    report_title = "Recurring Cashflow"

    @property
    def _rules_path(self) -> Path:
        return Path(self.ledger.beancount_file_path).resolve().parent / "fava-recurring-transactions.json"

    def recurring_transactions(self) -> list[dict[str, object]]:
        """Return saved recurring transaction rules."""
        try:
            rules = json.loads(self._rules_path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return []
        if not isinstance(rules, list):
            raise ValueError("The recurring transaction file must contain a JSON list.")
        return rules

    def accounts(self) -> Sequence[str]:
        """Return ledger accounts for the report's account selector."""
        return sorted(self.ledger.accounts)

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
        end_date = date(
            today.year + end_month // 12,
            end_month % 12 + 1,
            min(today.day, monthrange(today.year + end_month // 12, end_month % 12 + 1)[1]),
        )

        balance = Decimal()
        for entry in self.ledger.all_entries:
            if isinstance(entry, Transaction) and entry.date <= today:
                for posting in entry.postings:
                    if posting.account == account and posting.units.currency == currency:
                        balance += posting.units.number

        events: list[tuple[date, str, Decimal]] = []
        for rule in self.recurring_transactions():
            if not isinstance(rule, dict) or rule.get("frequency") not in _FREQUENCIES:
                continue
            try:
                start = date.fromisoformat(str(rule["start_date"]))
                stop = date.fromisoformat(str(rule["end_date"])) if rule.get("end_date") else None
                postings = rule["postings"]
                if not isinstance(postings, list):
                    continue
                amount = sum(
                    (
                        Decimal(str(posting["amount"]))
                        for posting in postings
                        if posting["account"] == account and posting["currency"] == currency
                    ),
                    Decimal(),
                )
            except (KeyError, TypeError, ValueError):
                continue
            occurrence = start
            anchor_day = start.day
            while occurrence < today:
                occurrence = _next_occurrence(occurrence, str(rule["frequency"]), anchor_day)
            while occurrence <= end_date and (stop is None or occurrence <= stop):
                if amount:
                    events.append((occurrence, str(rule.get("narration", "Recurring transaction")), amount))
                occurrence = _next_occurrence(occurrence, str(rule["frequency"]), anchor_day)

        rows: list[dict[str, object]] = []
        for event_date, narration, amount in sorted(events):
            balance += amount
            rows.append({"date": event_date, "narration": narration, "amount": amount, "balance": balance})
        return rows

    @extension_endpoint(methods=["POST"])
    def add(self) -> Response:
        """Save a recurring transaction template submitted by the report form."""
        try:
            name = request.form.get("name", "").strip()
            narration = request.form.get("narration", "").strip()
            frequency = request.form.get("frequency", "")
            start = date.fromisoformat(request.form.get("start_date", ""))
            end_text = request.form.get("end_date", "").strip()
            end = date.fromisoformat(end_text) if end_text else None
            postings = _parse_postings(request.form.get("postings", ""))
            if not name or not narration:
                raise ValueError("Name and narration are required.")
            if frequency not in _FREQUENCIES:
                raise ValueError("Choose a supported frequency.")
            if end is not None and end < start:
                raise ValueError("The end date must be on or after the start date.")
            rules = self.recurring_transactions()
            rules.append({
                "id": uuid.uuid4().hex,
                "name": name,
                "narration": narration,
                "frequency": frequency,
                "start_date": start.isoformat(),
                "end_date": end.isoformat() if end else "",
                "postings": postings,
            })
            self._rules_path.write_text(json.dumps(rules, indent=2) + "\n", encoding="utf-8")
        except (OSError, ValueError) as error:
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
