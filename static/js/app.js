
const modal = document.getElementById("expense-modal");
const openButton = document.getElementById("open-expense-modal");
const closeButton = document.getElementById("close-expense-modal");
const overlay = document.getElementById("modal-overlay");

function openModal() {
    modal.classList.add("active");
    document.body.classList.add("modal-open");
    const amountInput = document.getElementById("amount");
    if (amountInput) {
        setTimeout(() => {
            amountInput.focus();
        }, 100);
    }
}

function closeModal() {
    modal.classList.remove("active");
    document.body.classList.remove("modal-open");
}

openButton.addEventListener("click", openModal);
closeButton.addEventListener("click", closeModal);
overlay.addEventListener("click", closeModal);

document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && modal.classList.contains("active")) {
        closeModal();
    }
});

/* =========================
   MONTH
   ========================= */

const monthSelector = document.getElementById("month-selector");
const monthlyTotal = document.getElementById("monthly-total");
const categoryGrid = document.getElementById("category-grid");
const recentExpenses = document.getElementById("recent-expenses");
const chartContainer = document.getElementById("chart-container");
const budgetMonth = document.getElementById("budget-month");
const budgetStatus = document.getElementById("budget-status");
const budgetSpent = document.getElementById("budget-spent");
const budgetTotal = document.getElementById("budget-total");
const budgetProgress = document.getElementById("budget-progress");

let categoryLabels = [...initialCategoryLabels];
let categoryValues = [...initialCategoryValues];

function formatMoney(value) {
    return `${Number(value).toFixed(2)} zł`;
}

function updateBudget(data) {
    budgetMonth.value = data.month;
    budgetSpent.textContent = formatMoney(data.monthly_total);

    if (data.budget_amount > 0) {
        budgetTotal.textContent = formatMoney(data.budget_amount);
        const remaining = Number(data.remaining_budget);

        if (remaining >= 0) {
            budgetStatus.textContent = `Pozostało ${formatMoney(remaining)}`;
        } else {
            budgetStatus.textContent = `Przekroczono budżet o ${formatMoney(Math.abs(remaining))}`;
        }

        budgetProgress.style.width = `${Math.min(data.budget_percentage, 100)}%`;
    } else {
        budgetTotal.textContent = "—";
        budgetStatus.textContent = "Nie ustawiono budżetu";
        budgetProgress.style.width = "0%";
    }
}

function renderCategories(categoryTotals) {
    categoryGrid.innerHTML = "";
    const entries = Object.entries(categoryTotals);

    if (entries.length === 0) {
        categoryGrid.innerHTML = "<p>Brak wydatków w tym miesiącu.</p>";
        return;
    }

    entries.forEach(([name, value]) => {
        const card = document.createElement("div");
        card.className = "category-card";
        card.innerHTML = `
            <div class="category-name">${name}</div>
            <div class="category-value">${formatMoney(value)}</div>
        `;
        categoryGrid.appendChild(card);
    });
}

function createExpenseElement(expense) {
    const element = document.createElement("div");
    element.className = "expense";

    const info = document.createElement("div");
    info.className = "expense-info";

    const description = document.createElement("div");
    description.className = "expense-description";
    description.textContent = expense.description;

    const meta = document.createElement("div");
    meta.className = "expense-meta";
    meta.textContent = `${expense.category} · ${expense.date}`;

    info.appendChild(description);
    info.appendChild(meta);

    const actions = document.createElement("div");
    actions.className = "expense-actions";

    const amount = document.createElement("span");
    amount.className = "expense-amount";
    amount.textContent = formatMoney(expense.amount);

    const editButton = document.createElement("a");
    editButton.className = "button button-secondary";
    editButton.href = `/edit-expense/${expense.id}`;
    editButton.textContent = "Edytuj";

    const deleteForm = document.createElement("form");
    deleteForm.action = `/delete-expense/${expense.id}`;
    deleteForm.method = "POST";

    const deleteButton = document.createElement("button");
    deleteButton.type = "submit";
    deleteButton.className = "button button-danger";
    deleteButton.textContent = "Usuń";

    deleteForm.appendChild(deleteButton);
    actions.appendChild(amount);
    actions.appendChild(editButton);
    actions.appendChild(deleteForm);
    element.appendChild(info);
    element.appendChild(actions);

    return element;
}

function renderExpenses(expenses) {
    recentExpenses.innerHTML = "";

    const sortedExpenses = [...expenses].sort((a, b) => {
        return new Date(b.date) - new Date(a.date);
    });

    if (sortedExpenses.length === 0) {
        recentExpenses.innerHTML = "<p>Brak wydatków.</p>";
        return;
    }

    sortedExpenses.slice(0, 5).forEach((expense) => {
        recentExpenses.appendChild(createExpenseElement(expense));
    });
}

function drawChart() {
    let canvas = document.getElementById("category-chart");

    if (!canvas) {
        canvas = document.createElement("canvas");
        canvas.id = "category-chart";
        chartContainer.innerHTML = "";
        chartContainer.appendChild(canvas);
    }

    if (categoryValues.length === 0) {
        chartContainer.innerHTML = "<p>Brak wydatków w tym miesiącu.</p>";
        return;
    }

    const ctx = canvas.getContext("2d");
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const dpr = window.devicePixelRatio || 1;

    canvas.width = width * dpr;
    canvas.height = height * dpr;

    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

    const centerX = width / 2;
    const centerY = height / 2;
    const radius = Math.min(width, height) / 2 - 20;

    const total = categoryValues.reduce(
        (sum, value) => sum + Number(value),
        0
    );

    let startAngle = -Math.PI / 2;

    ctx.clearRect(0, 0, width, height);

    categoryValues.forEach((value, index) => {
        const sliceAngle = (value / total) * Math.PI * 2;
        const endAngle = startAngle + sliceAngle;

        ctx.beginPath();
        ctx.moveTo(centerX, centerY);
        ctx.arc(
            centerX,
            centerY,
            radius,
            startAngle,
            endAngle
        );
        ctx.closePath();

        const hue = index * 360 / categoryValues.length;
        ctx.fillStyle = `hsl(${hue}, 70%, 55%)`;
        ctx.fill();

        startAngle = endAngle;
    });

    const holeRadius = radius * 0.55;

    ctx.beginPath();
    ctx.arc(
        centerX,
        centerY,
        holeRadius,
        0,
        Math.PI * 2
    );

    ctx.fillStyle = "#ffffff";
    ctx.fill();

    ctx.fillStyle = "#1d1d1f";
    ctx.font = "600 18px sans-serif";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";

    ctx.fillText(
        formatMoney(total),
        centerX,
        centerY
    );
}

/* =========================
   EXPENSE FILTERS
   ========================= */

const expenseSearch = document.getElementById("expense-search");
const expenseCategoryFilter = document.getElementById("expense-category-filter");
const expenseDateFrom = document.getElementById("expense-date-from");
const expenseDateTo = document.getElementById("expense-date-to");
const expenseAmountFrom = document.getElementById("expense-amount-from");
const expenseAmountTo = document.getElementById("expense-amount-to");
const clearFiltersButton = document.getElementById("clear-filters");
const expensesCount = document.getElementById("expenses-count");
const noFilterResults = document.getElementById("no-filter-results");

function filterExpenses() {
    const search = expenseSearch.value.trim().toLowerCase();
    const category = expenseCategoryFilter.value;
    const dateFrom = expenseDateFrom.value;
    const dateTo = expenseDateTo.value;
    const amountFrom = expenseAmountFrom.value !== ""
        ? Number(expenseAmountFrom.value)
        : null;
    const amountTo = expenseAmountTo.value !== ""
        ? Number(expenseAmountTo.value)
        : null;

    const expenses = document.querySelectorAll(
        "#all-expenses .filter-expense"
    );

    let visibleCount = 0;

    expenses.forEach((expense) => {
        const description = expense.dataset.description || "";
        const expenseCategory = expense.dataset.category || "";
        const expenseDate = expense.dataset.date || "";
        const expenseAmount = Number(expense.dataset.amount || 0);

        const matchesSearch =
            !search ||
            description.includes(search) ||
            expenseCategory.toLowerCase().includes(search);

        const matchesCategory =
            !category ||
            expenseCategory === category;

        const matchesDateFrom =
            !dateFrom ||
            expenseDate >= dateFrom;

        const matchesDateTo =
            !dateTo ||
            expenseDate <= dateTo;

        const matchesAmountFrom =
            amountFrom === null ||
            expenseAmount >= amountFrom;

        const matchesAmountTo =
            amountTo === null ||
            expenseAmount <= amountTo;

        const visible =
            matchesSearch &&
            matchesCategory &&
            matchesDateFrom &&
            matchesDateTo &&
            matchesAmountFrom &&
            matchesAmountTo;

        expense.style.display = visible ? "" : "none";

        if (visible) {
            visibleCount++;
        }
    });

    expensesCount.textContent =
        `${visibleCount} ${visibleCount === 1 ? "wydatek" : "wydatków"}`;

    noFilterResults.style.display =
        expenses.length > 0 && visibleCount === 0
            ? "block"
            : "none";
}

function clearFilters() {
    expenseSearch.value = "";
    expenseCategoryFilter.value = "";
    expenseDateFrom.value = "";
    expenseDateTo.value = "";
    expenseAmountFrom.value = "";
    expenseAmountTo.value = "";
    filterExpenses();
}

[
    expenseSearch,
    expenseCategoryFilter,
    expenseDateFrom,
    expenseDateTo,
    expenseAmountFrom,
    expenseAmountTo
].forEach((input) => {
    input.addEventListener("input", filterExpenses);
    input.addEventListener("change", filterExpenses);
});

clearFiltersButton.addEventListener(
    "click",
    clearFilters
);

filterExpenses();

/* =========================
   MONTH LOADING
   ========================= */

async function loadMonth(month) {
    try {
        const response = await fetch(`/api/month?month=${month}`);

        if (!response.ok) {
            throw new Error("Nie udało się pobrać danych.");
        }

        const data = await response.json();

        monthlyTotal.textContent =
            formatMoney(data.monthly_total);

        categoryLabels =
            Object.keys(data.category_totals);

        categoryValues =
            Object.values(data.category_totals);

        updateBudget(data);

        renderCategories(
            data.category_totals
        );

        renderExpenses(
            data.expenses
        );

        drawChart();

        const url =
            new URL(window.location.href);

        url.searchParams.set(
            "month",
            month
        );

        window.history.replaceState(
            {},
            "",
            url
        );
    } catch (error) {
        console.error(error);
        alert("Nie udało się załadować danych.");
    }
}

monthSelector.addEventListener(
    "change",
    () => {
        loadMonth(monthSelector.value);
    }
);

window.addEventListener(
    "resize",
    drawChart
);

drawChart();

if ("serviceWorker" in navigator) {
    window.addEventListener("load", () => {
        navigator.serviceWorker.register("/sw.js")
            .then(() => {
                console.log("Spend Service Worker działa.");
            })
            .catch((error) => {
                console.error(
                    "Błąd Service Workera:",
                    error
                );
            });
    });
}

// =========================================================
// Haptyka: Android (Vibration API) + iOS Safari Hack
// =========================================================
let iosHapticElement = null;

function triggerHaptic(type = "light") {
    // 1. Ścieżka dla Androida i przeglądarek wspierających Vibration API
    if ("vibrate" in navigator) {
        if (type === "light") {
            navigator.vibrate(10);
        } else if (type === "medium") {
            navigator.vibrate(25);
        } else if (type === "warning") {
            navigator.vibrate([30, 50, 30]);
        }
        return;
    }

    // 2. Ścieżka dla iOS (wywołanie Taptic Engine przez zdarzenie switch)
    try {
        if (!iosHapticElement) {
            iosHapticElement = document.createElement("input");
            iosHapticElement.type = "checkbox";
            iosHapticElement.setAttribute("switch", "");
            iosHapticElement.style.position = "fixed";
            iosHapticElement.style.top = "-9999px";
            iosHapticElement.style.left = "-9999px";
            iosHapticElement.style.opacity = "0";
            iosHapticElement.style.pointerEvents = "none";
            document.body.appendChild(iosHapticElement);
        }
        // Wymuszenie kliknięcia wywołuje sprzętowy impuls w iOS
        iosHapticElement.click();
    } catch (e) {
        // Ciche zignorowanie, jeśli wersja iOS blokuje zdarzenie
    }
}