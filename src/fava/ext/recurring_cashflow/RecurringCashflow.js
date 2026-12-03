// @ts-check

/** @type import("../../../../frontend/src/extension-api").ExtensionModule */
export default {
  onExtensionPageLoad() {
    const typeSelect = document.getElementById("recurring-transaction-type");
    const expenseLabel = document.getElementById("expense-account-label");
    const incomeLabel = document.getElementById("income-account-label");
    const expenseSelect = document.getElementById("recurring-expense-account");
    const incomeSelect = document.getElementById("recurring-income-account");

    if (
      typeSelect instanceof HTMLSelectElement &&
      expenseLabel instanceof HTMLLabelElement &&
      incomeLabel instanceof HTMLLabelElement &&
      expenseSelect instanceof HTMLSelectElement &&
      incomeSelect instanceof HTMLSelectElement
    ) {
      const updateCategoryAccounts = () => {
        const incomeSelected = typeSelect.value === "income";
        expenseLabel.hidden = incomeSelected;
        incomeLabel.hidden = !incomeSelected;
        expenseSelect.disabled = incomeSelected;
        expenseSelect.required = !incomeSelected;
        incomeSelect.disabled = !incomeSelected;
        incomeSelect.required = incomeSelected;
      };
      typeSelect.addEventListener("change", updateCategoryAccounts);
      updateCategoryAccounts();
    }

    const chart = document.getElementById("recurring-cashflow-chart");
    const dataElement = document.getElementById("recurring-cashflow-chart-data");
    const transactionList = document.getElementById("recurring-cashflow-transactions");
    if (!chart || !dataElement || !transactionList) return;

    /** @type {{date: string; narration: string; amount: number; balance: number; transactions?: {narration: string; amount: number}[]}[]} */
    let rows;
    try {
      rows = JSON.parse(dataElement.textContent || "[]");
    } catch {
      return;
    }
    if (!rows.length) return;

    const namespace = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(namespace, "svg");
    const width = 900;
    const height = 300;
    const margin = { top: 20, right: 24, bottom: 42, left: 72 };
    const plotWidth = width - margin.left - margin.right;
    const plotHeight = height - margin.top - margin.bottom;
    svg.setAttribute("viewBox", `0 0 ${width} ${height}`);
    svg.setAttribute("role", "group");
    svg.setAttribute("aria-label", "Projected account balance over time. Select a point to inspect transactions.");
    svg.style.width = "100%";
    svg.style.height = "auto";
    svg.style.maxHeight = `${height}px`;

    const times = rows.map((row) => new Date(row.date).getTime());
    const values = rows.map((row) => Number(row.balance));
    const minTime = Math.min(...times);
    const maxTime = Math.max(...times);
    const minValue = Math.min(0, ...values);
    const maxValue = Math.max(0, ...values);
    const x = (time) => margin.left + ((time - minTime) / (maxTime - minTime || 1)) * plotWidth;
    const y = (value) => margin.top + (1 - (value - minValue) / (maxValue - minValue || 1)) * plotHeight;

    const axis = document.createElementNS(namespace, "path");
    axis.setAttribute("d", `M${margin.left},${margin.top}V${height - margin.bottom}H${width - margin.right}`);
    axis.setAttribute("fill", "none");
    axis.setAttribute("stroke", "currentColor");
    axis.setAttribute("opacity", "0.5");
    svg.append(axis);

    const path = document.createElementNS(namespace, "path");
    path.setAttribute("d", rows.map((row, index) => `${index ? "L" : "M"}${x(times[index])},${y(Number(row.balance))}`).join(" "));
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "#3979b7");
    path.setAttribute("stroke-width", "3");
    svg.append(path);

    const updateDetails = (row) => {
      transactionList.replaceChildren();
      const heading = document.createElement("p");
      const balance = Number(row.balance).toLocaleString(undefined, { maximumFractionDigits: 2 });
      heading.textContent = `${new Date(row.date).toLocaleDateString()} — projected balance ${balance}`;
      const details = document.getElementById("recurring-cashflow-point-details");
      details?.querySelector("h3")?.after(heading);
      const transactions = row.transactions || [];
      if (!transactions.length) {
        const item = document.createElement("li");
        item.textContent = row.narration || "No scheduled transaction (starting balance).";
        transactionList.append(item);
        return;
      }
      for (const transaction of transactions) {
        const item = document.createElement("li");
        const amount = Number(transaction.amount).toLocaleString(undefined, { maximumFractionDigits: 2 });
        item.textContent = `${transaction.narration}: ${amount}`;
        transactionList.append(item);
      }
    };

    rows.forEach((row, index) => {
      const point = document.createElementNS(namespace, "circle");
      point.setAttribute("cx", String(x(times[index])));
      point.setAttribute("cy", String(y(Number(row.balance))));
      point.setAttribute("r", "6");
      point.setAttribute("fill", "#3979b7");
      point.setAttribute("stroke", "white");
      point.setAttribute("stroke-width", "2");
      point.setAttribute("tabindex", "0");
      point.setAttribute("role", "button");
      point.setAttribute("aria-label", `${new Date(row.date).toLocaleDateString()}, projected balance ${row.balance}. Select to list transactions.`);
      point.style.cursor = "pointer";
      point.addEventListener("mouseenter", () => updateDetails(row));
      point.addEventListener("focus", () => updateDetails(row));
      point.addEventListener("click", () => updateDetails(row));
      point.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          updateDetails(row);
        }
      });
      svg.append(point);
    });
    chart.replaceChildren(svg);
    updateDetails(rows[0]);
  },
};
