// @ts-check

/** @type import("../../../../frontend/src/extension-api").ExtensionModule */
export default {
  onExtensionPageLoad() {
    const typeSelect = document.getElementById("recurring-transaction-type");
    const categorySelect = document.getElementById("recurring-category-account");

    if (
      !(typeSelect instanceof HTMLSelectElement) ||
      !(categorySelect instanceof HTMLSelectElement)
    ) {
      return;
    }

    const optionsByType = new Map(
      [...categorySelect.querySelectorAll("optgroup")].map((group) => [
        group.dataset.transactionType,
        [...group.querySelectorAll("option")],
      ]),
    );

    const updateCategoryAccounts = () => {
      const previousValue = categorySelect.value;
      const options = optionsByType.get(typeSelect.value) || [];
      const selectedOption = options.find(
        (option) => option.value === previousValue && !option.disabled,
      );
      const nextOptions = options.map((option) => {
        const clone = /** @type {HTMLOptionElement} */ (option.cloneNode(true));
        clone.selected = false;
        return clone;
      });
      categorySelect.replaceChildren(...nextOptions);
      if (selectedOption) {
        categorySelect.value = selectedOption.value;
      } else {
        const firstAvailable = nextOptions.find((option) => !option.disabled);
        if (firstAvailable) categorySelect.value = firstAvailable.value;
      }
    };

    typeSelect.addEventListener("change", updateCategoryAccounts);
    updateCategoryAccounts();
  },
};
