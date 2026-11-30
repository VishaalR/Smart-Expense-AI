/* ==========================================================================
   SmartExpenseAI - Budgets Page Logic
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
    if (!getToken()) return;

    const today = new Date();
    document.getElementById("select-month").value = today.getMonth() + 1;
    document.getElementById("select-year").value = today.getFullYear();

    loadBudgets();

    document.getElementById("select-month").addEventListener("change", loadBudgets);
    document.getElementById("select-year").addEventListener("change", loadBudgets);
    setupBudgetModal();
});

async function loadBudgets() {
    const month = document.getElementById("select-month").value;
    const year = document.getElementById("select-year").value;

    try {
        const statuses = await apiRequest(`/api/budgets/status?month=${month}&year=${year}`);
        renderBudgetsList(statuses);
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderBudgetsList(statuses) {
    const container = document.getElementById("budgets-grid");
    if (!container) return;

    if (!statuses || statuses.length === 0) {
        container.innerHTML = `
            <div class="card" style="grid-column: 1 / -1; text-align: center; padding: 3rem; color: var(--text-muted);">
                <p style="font-size: 1.1rem;">No budgets configured for this month.</p>
                <button class="btn btn-primary" style="margin-top: 1rem;" onclick="document.getElementById('modal-set-budget').classList.add('active')">+ Set Budget Now</button>
            </div>
        `;
        return;
    }

    container.innerHTML = statuses.map(b => {
        const fillClass = b.is_exceeded ? "progress-bar-fill exceeded" : "progress-bar-fill";
        const badgeClass = b.is_exceeded ? "badge-danger" : (b.percentage_used >= 85 ? "badge-warning" : "badge-success");
        
        return `
            <div class="card">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem;">
                    <div>
                        <h3 style="font-size: 1.2rem; font-weight: 700; color: var(--text-main);">${b.category}</h3>
                        <span style="font-size: 0.85rem; color: var(--text-dim);">Budget Limit: ${formatCurrency(b.budget_amount)}</span>
                    </div>
                    <span class="badge ${badgeClass}">${b.percentage_used}% Used</span>
                </div>
                
                <div class="progress-bar-bg">
                    <div class="${fillClass}" style="width: ${Math.min(100, b.percentage_used)}%;"></div>
                </div>

                <div style="display: flex; justify-content: space-between; font-size: 0.9rem; margin-top: 0.8rem; color: var(--text-muted);">
                    <span>Spent: <strong>${formatCurrency(b.actual_spent)}</strong></span>
                    <span>Remaining: <strong>${formatCurrency(b.remaining_amount)}</strong></span>
                </div>

                <div style="margin-top: 1rem; font-size: 0.85rem; color: ${b.is_exceeded ? '#f87171' : '#34d399'}; display: flex; justify-content: space-between; align-items: center;">
                    <span>${b.status_message}</span>
                    <button class="btn-danger" style="padding: 0.25rem 0.5rem; font-size: 0.75rem;" onclick="deleteBudget(${b.id})">Delete</button>
                </div>
            </div>
        `;
    }).join("");
}

async function deleteBudget(budgetId) {
    if (!confirm("Are you sure you want to delete this budget limit?")) return;
    try {
        await apiRequest(`/api/budgets/${budgetId}`, "DELETE");
        showToast("Budget limit deleted");
        loadBudgets();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function setupBudgetModal() {
    const modal = document.getElementById("modal-set-budget");
    const btnOpen = document.getElementById("btn-set-budget-page");
    const btnClose = document.getElementById("close-set-budget");
    const form = document.getElementById("form-set-budget");

    if (btnOpen && modal) {
        btnOpen.addEventListener("click", () => modal.classList.add("active"));
    }
    if (btnClose && modal) {
        btnClose.addEventListener("click", () => modal.classList.remove("active"));
    }

    if (form) {
        const today = new Date();
        document.getElementById("budget-month").value = today.getMonth() + 1;
        document.getElementById("budget-year").value = today.getFullYear();

        form.addEventListener("submit", async (e) => {
            e.preventDefault();
            const body = {
                category: document.getElementById("budget-category").value || null,
                amount: parseFloat(document.getElementById("budget-amount").value),
                month: parseInt(document.getElementById("budget-month").value),
                year: parseInt(document.getElementById("budget-year").value)
            };

            try {
                await apiRequest("/api/budgets", "POST", body);
                showToast("Budget saved!");
                modal.classList.remove("active");
                form.reset();
                loadBudgets();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }
}
