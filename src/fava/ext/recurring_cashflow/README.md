# Recurring Cashflow extension

Add `2026-01-01 custom "fava-extension" "fava.ext.recurring_cashflow"` to your Beancount file to enable this report.

Choose the asset or credit-card account above the transaction form. Enter the description first, choose income or expense and a category account, then the amount, frequency and dates. Currency is the ledger's first `operating_currency`. Existing templates can be edited using the **Edit** link next to each saved template; save changes to replace it, or cancel to leave it unchanged. Templates are stored in `fava-recurring-transactions.json` beside your main ledger and are only used for projections, not automatically posted.

Liability accounts are recognized as credit cards if their name includes `credit card`, `visa`, `mastercard`, `amex`, `discover`, or `cc`, or the account's open directive has `fava-recurring-account-type: "credit-card"`.
