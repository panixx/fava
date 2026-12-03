// @ts-check

/** @type import("../../../../frontend/src/extension-api").ExtensionModule */
export default {
  onExtensionPageLoad() {
    const typeSelect = document.getElementById("recurring-transaction-type");
    const categorySelect = document.getElementById("recurring-category-account");
    const categoryLabel = document.getElementById("category-account-label");
    if (
      !(typeSelect instanceof HTMLSelectElement) ||
      !(categorySelect instanceof HTMLSelectElement) ||
      !categoryLabel
    ) {
      return;
    }

    const updateCategoryAccounts = () => {
      const type = typeSelect.value;
      const currentValue = categorySelect.value;
      let firstAvailable = "";
      for (const option of categorySelect.options) {
        const available = option.dataset.transactionType === type;
        option.hidden = !available;
        option.disabled = !available;
        if (available && !firstAvailable) firstAvailable = option.value;
      }
      if (categorySelect.selectedOptions[0]?.disabled) {
        categorySelect.value = firstAvailable;
      } else if (currentValue) {
        categorySelect.value = currentValue;
      }
      categoryLabel.firstChild!.textContent =
        type === "income" ? "Income account " : "Expense account ";
    };

    typeSelect.addEventListener("change", updateCategoryAccounts);
    updateCategoryAccounts();
  },
};
