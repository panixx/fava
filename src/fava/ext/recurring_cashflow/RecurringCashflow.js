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
      !(typeSelect instanceof HTMLSelectElement) ||
      !(expenseLabel instanceof HTMLLabelElement) ||
      !(incomeLabel instanceof HTMLLabelElement) ||
      !(expenseSelect instanceof HTMLSelectElement) ||
      !(incomeSelect instanceof HTMLSelectElement)
    ) {
      return;
    }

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
  },
};
