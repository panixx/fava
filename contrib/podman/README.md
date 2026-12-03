# Run Fava with Podman

This setup builds the recurring-cashflow branch into a local container image. It does not use a prebuilt Fava image: the `Containerfile` clones `copilot/recurring-cashflow` and installs that source, so the extension is available in the container.

## Build

From the repository root:

```sh
podman build -t fava-recurring -f contrib/podman/Containerfile .
```

To build from another branch or fork, pass build arguments:

```sh
podman build -t fava-recurring \
  --build-arg FAVA_REPO=https://github.com/OWNER/fava.git \
  --build-arg FAVA_REF=BRANCH \
  -f contrib/podman/Containerfile .
```

## Run the demo ledger

Create a host directory and copy the example ledger into it:

```sh
mkdir -p fava-ledger
cp contrib/podman/main.beancount fava-ledger/main.beancount
podman run --rm --name fava-recurring \
  -p 5000:5000 \
  -v "$PWD/fava-ledger:/ledger:Z" \
  fava-recurring
```

Open <http://localhost:5000/>. In the **Recurring Cashflow** report, try adding a monthly rent template with these postings:

```text
Assets:Checking | -1200.00 | USD
Expenses:Rent | 1200.00 | USD
```

The rules are saved in `fava-ledger/fava-recurring-transactions.json`, alongside the ledger, and survive container removal. The `:Z` volume suffix is for SELinux systems such as Fedora; omit it on systems that do not use SELinux. To test with your own ledger, place its main `.beancount` file in the mounted directory as `main.beancount`, and ensure it contains the extension declaration documented in `src/fava/ext/recurring_cashflow/README.md`.

For a persistent background container, remove `--rm` and add `-d`; stop it with `podman stop fava-recurring`. The container listens on all interfaces inside the container, while the port is published on the host. This example is intended for local testing—do not expose it to an untrusted network without adding appropriate authentication and access controls.
