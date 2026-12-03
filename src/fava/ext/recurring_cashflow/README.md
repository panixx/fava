# Recurring Cashflow extension

This Fava extension lets you save recurring transaction templates and project their impact on an account's balance. It is included in Fava and does not require installing another package.

Add the extension to your Beancount file:

```beancount
2026-01-01 custom "fava-extension" "fava.ext.recurring_cashflow"
```

Open **Recurring Cashflow** in Fava's sidebar. Create a template by entering its name, narration, frequency (weekly, monthly, or yearly), first date, optional last date, and balanced postings. Posting lines use this format:

```text
Assets:Checking | -120.00 | USD
Expenses:Rent | 120.00 | USD
```

Fava stores the templates in `fava-recurring-transactions.json` beside the main Beancount file. The projection starts with the selected account's posted transaction balance through today, then applies matching scheduled postings over the selected horizon (up to 24 months). **Forecast occurrences are not written into the ledger or automatically posted.**

The initial version supports a single currency per projected balance and weekly, monthly, or yearly schedules. Monthly/yearly schedules preserve the original day when possible and clamp dates to the last day of shorter months. Back up or version-control the sidecar file along with your ledger if you want to preserve the templates.
