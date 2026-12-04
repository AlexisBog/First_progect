document.addEventListener("DOMContentLoaded", function () {
    console.log("Expense Tracker завантажився!");

    // Форматування чисел як грошей
    function formatMoney(amount) {
        return amount.toLocaleString("uk-UA", {
            style: "currency",
            currency: "UAH",
        });
    }

    // Підказка з повною сумою при наведенні на великі показники
    const amounts = document.querySelectorAll(".amount");
    amounts.forEach(function (el) {
        const value = parseFloat(el.textContent.replace(/\s/g, "").replace(",", "."));
        if (!isNaN(value)) {
            el.title = formatMoney(value);
            el.style.cursor = "pointer";
        }
    });
});
