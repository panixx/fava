# Recurring Cashflow extension

This Fava extension lets you save recurring transaction templates and project their impact on an account's balance. Add the extension to your Beancount file:

```beancount
2026-01-01 custom "fava-extension" "fava.ext.recurring_cashflow"
```

Open **Recurring Cashflow** in Fava's sidebar. The form selects a cash/asset account (or a liability account marked or named as a credit card), an expense account, an optional description, amount, operating currency, frequency, and start/end dates. Operating currencies are taken from the ledger's `operating_currency` option. Schedules include weekly, bi-weekly, monthly, every two months, quarterly, semi-annual, and annual. Monthly schedules clamp to the last day of shorter months when needed.

For liability accounts to be recognized as credit cards, include `credit card`, `visa`, `mastercard`, `amex`, `discover`, or `cc` in the account name, or mark its `open` directive with:

```beancount
fava-recurring-account-type: "credit-card"
```

Fava stores templates in `fava-recurring-transactions.json` beside the main Beancount file. These templates are for projections only; they are not automatically written to the ledger. The forecast starts with the selected account's posted transaction balance through today, then applies matching scheduled postings over the selected horizon (up to 24 months). Back up or version-control the sidecar file with your ledger if you want to preserve the templates.
