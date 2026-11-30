/* ==========================================================================
   SmartExpenseAI - Dashboard Logic
   ========================================================================== */

let incomeExpenseChart = null;
let categoryChart = null;

document.addEventListener("DOMContentLoaded", () => {
    if (!getToken()) return;

    loadDashboardData();
    setupModals();
});

async function loadDashboardData() {
    try {
        // 1. Analytics Summary
        const summary = await apiRequest("/api/analytics/summary");
        document.getElementById("total-balance").innerText = formatCurrency(summary.net_balance);
        document.getElementById("monthly-income").innerText = formatCurrency(summary.current_month_income);
        document.getElementById("monthly-expense").innerText = formatCurrency(summary.current_month_expense);
        document.getElementById("monthly-savings").innerText = formatCurrency(summary.savings);

        // 2. ML Prediction & Forecast
        const pred = await apiRequest("/api/predictions/latest");
        renderForecastBanner(pred);

        // 3. Render Income vs Expense Trend Chart
        const trendData = await apiRequest("/api/analytics/monthly-trend?months=6");
        renderTrendChart(trendData);

        // 4. Render Category Breakdown Chart
        const categoryData = await apiRequest("/api/analytics/category-breakdown");
        renderCategoryChart(categoryData);

        // 5. Load Recent Transactions
        const txRes = await apiRequest("/api/transactions?limit=6");
        renderRecentTransactions(txRes.transactions);

    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderForecastBanner(pred) {
    const banner = document.getElementById("forecast-container");
    if (!banner) return;

    if (pred.status === "insufficient_data") {
        banner.innerHTML = `
            <div class="card forecast-card">
                <div class="forecast-header">
                    <div>
                        <h3 style="font-size: 1.2rem; font-weight: 700; color: #a5b4fc;">🤖 AI Expense Forecast Status</h3>
                        <p style="color: var(--text-muted); font-size: 0.9rem; margin-top: 0.2rem;">${pred.message}</p>
                    </div>
                    <span class="badge badge-warning">AI Prediction Unavailable</span>
                </div>
                <div style="background: rgba(245, 158, 11, 0.1); padding: 1rem; border-radius: 10px; border: 1px solid rgba(245, 158, 11, 0.2); font-size: 0.9rem;">
                    💡 <strong>How to activate ML forecasting:</strong> Please import sample data or record transactions covering at least 3 distinct months.
                </div>
            </div>
        `;
        return;
    }

    // Success prediction
    let badgeClass = "badge-success";
    if (pred.forecast_status === "Likely to exceed budget") {
        badgeClass = "badge-danger";
    } else if (pred.forecast_status === "No Budget Set") {
        badgeClass = "badge-info";
    }

    const budgetText = pred.monthly_budget ? formatCurrency(pred.monthly_budget) : "Not Set";
    const remText = pred.expected_remaining_budget !== null ? formatCurrency(pred.expected_remaining_budget) : "N/A";

    banner.innerHTML = `
        <div class="card forecast-card">
            <div class="forecast-header">
                <div>
                    <h3 style="font-size: 1.25rem; font-weight: 700; color: #a5b4fc;">🤖 AI Month-End Expense Forecast</h3>
                    <p style="color: var(--text-muted); font-size: 0.88rem; margin-top: 0.2rem;">
                        ${pred.confidence_status} (Model: <strong>${pred.model_name}</strong> | MAE: ₹${pred.mae})
                    </p>
                </div>
                <span class="badge ${badgeClass}">${pred.forecast_status || 'Active'}</span>
            </div>
            <div class="forecast-grid">
                <div>
                    <div class="metric-title">Current Month Spending</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: var(--text-main);">${formatCurrency(pred.current_month_actual)}</div>
                    <div class="metric-subtitle">Actual so far</div>
                </div>
                <div>
                    <div class="metric-title">Predicted Month-End Expense</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: #818cf8;">${formatCurrency(pred.predicted_expense)}</div>
                    <div class="metric-subtitle">Forecasted by ML Model</div>
                </div>
                <div>
                    <div class="metric-title">Monthly Overall Budget</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: var(--text-main);">${budgetText}</div>
                    <div class="metric-subtitle">Target limit</div>
                </div>
                <div>
                    <div class="metric-title">Expected Remaining Budget</div>
                    <div style="font-size: 1.5rem; font-weight: 700; color: ${pred.expected_remaining_budget < 0 ? '#f87171' : '#34d399'};">${remText}</div>
                    <div class="metric-subtitle">${pred.expected_remaining_budget < 0 ? 'Over budget forecast' : 'Expected surplus'}</div>
                </div>
            </div>
        </div>
    `;
}

function renderTrendChart(trendData) {
    const ctx = document.getElementById("trendChart");
    if (!ctx) return;

    const labels = trendData.map(d => d.month);
    const incomeSeries = trendData.map(d => d.income);
    const expenseSeries = trendData.map(d => d.expense);

    if (incomeExpenseChart) incomeExpenseChart.destroy();

    incomeExpenseChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Income',
                    data: incomeSeries,
                    backgroundColor: '#10b981',
                    borderRadius: 6
                },
                {
                    label: 'Expense',
                    data: expenseSeries,
                    backgroundColor: '#ef4444',
                    borderRadius: 6
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { labels: { color: '#94a3b8', font: { family: 'Outfit' } } }
            },
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });
}

function renderCategoryChart(categoryData) {
    const ctx = document.getElementById("categoryChart");
    if (!ctx) return;

    if (!categoryData || categoryData.length === 0) {
        ctx.parentElement.innerHTML = `<div style="text-align: center; color: var(--text-muted); padding: 3rem;">No expense categories recorded yet</div>`;
        return;
    }

    const labels = categoryData.map(c => c.category);
    const data = categoryData.map(c => c.amount);
    const colors = [
        '#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
        '#0ea5e9', '#ec4899', '#14b8a6', '#f97316', '#64748b'
    ];

    if (categoryChart) categoryChart.destroy();

    categoryChart = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors.slice(0, labels.length),
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { position: 'right', labels: { color: '#94a3b8', font: { family: 'Outfit' } } }
            }
        }
    });
}

function renderRecentTransactions(transactions) {
    const tbody = document.getElementById("recent-tx-tbody");
    if (!tbody) return;

    if (!transactions || transactions.length === 0) {
        tbody.innerHTML = `<tr><td colspan="5" style="text-align:center; color: var(--text-muted); padding: 2rem;">No recent transactions. Add one or import sample CSV!</td></tr>`;
        return;
    }

    tbody.innerHTML = transactions.map(t => {
        const isInc = t.type === "INCOME";
        const amtClass = isInc ? "amount-income" : "amount-expense";
        const sign = isInc ? "+" : "-";
        return `
            <tr>
                <td>${formatDate(t.transaction_date)}</td>
                <td><strong>${t.category}</strong> <span style="font-size: 0.8rem; color: var(--text-dim);">(${t.description || 'No desc'})</span></td>
                <td><span class="badge badge-info">${t.payment_method}</span></td>
                <td><span class="badge ${t.source === 'CSV' ? 'badge-warning' : 'badge-success'}">${t.source}</span></td>
                <td class="${amtClass}">${sign}${formatCurrency(t.amount)}</td>
            </tr>
        `;
    }).join("");
}

function setupModals() {
    // Quick Add Transaction Modal
    const addTxBtn = document.getElementById("btn-add-tx");
    const addTxModal = document.getElementById("modal-add-tx");
    const closeAddTx = document.getElementById("close-add-tx");
    const addTxForm = document.getElementById("form-add-tx");

    if (addTxBtn && addTxModal) {
        addTxBtn.addEventListener("click", () => addTxModal.classList.add("active"));
        if (closeAddTx) closeAddTx.addEventListener("click", () => addTxModal.classList.remove("active"));
    }

    if (addTxForm) {
        addTxForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const body = {
                type: document.getElementById("tx-type").value,
                amount: parseFloat(document.getElementById("tx-amount").value),
                category: document.getElementById("tx-category").value,
                description: document.getElementById("tx-desc").value,
                transaction_date: document.getElementById("tx-date").value,
                payment_method: document.getElementById("tx-pm").value,
                source: "MANUAL"
            };

            try {
                await apiRequest("/api/transactions", "POST", body);
                showToast("Transaction saved successfully!");
                addTxModal.classList.remove("active");
                addTxForm.reset();
                loadDashboardData();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }

    // CSV Import Modal
    const importCsvBtn = document.getElementById("btn-import-csv");
    const importCsvModal = document.getElementById("modal-import-csv");
    const closeImportCsv = document.getElementById("close-import-csv");
    const importCsvForm = document.getElementById("form-import-csv");

    if (importCsvBtn && importCsvModal) {
        importCsvBtn.addEventListener("click", () => importCsvModal.classList.add("active"));
        if (closeImportCsv) closeImportCsv.addEventListener("click", () => importCsvModal.classList.remove("active"));
    }

    if (importCsvForm) {
        importCsvForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const fileInput = document.getElementById("csv-file");
            if (!fileInput.files || fileInput.files.length === 0) {
                showToast("Please select a CSV file to upload", "error");
                return;
            }

            const formData = new FormData();
            formData.append("file", fileInput.files[0]);

            try {
                const res = await apiRequest("/api/import/csv", "POST", formData, true);
                showToast(`Successfully imported ${res.successful_rows} transactions! (${res.failed_rows} failed)`);
                importCsvModal.classList.remove("active");
                importCsvForm.reset();
                loadDashboardData();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }

    // Set Budget Modal
    const setBudgetBtn = document.getElementById("btn-set-budget");
    const setBudgetModal = document.getElementById("modal-set-budget");
    const closeSetBudget = document.getElementById("close-set-budget");
    const setBudgetForm = document.getElementById("form-set-budget");

    if (setBudgetBtn && setBudgetModal) {
        setBudgetBtn.addEventListener("click", () => setBudgetModal.classList.add("active"));
        if (closeSetBudget) closeSetBudget.addEventListener("click", () => setBudgetModal.classList.remove("active"));
    }

    if (setBudgetForm) {
        const today = new Date();
        document.getElementById("budget-month").value = today.getMonth() + 1;
        document.getElementById("budget-year").value = today.getFullYear();

        setBudgetForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const body = {
                category: document.getElementById("budget-category").value || null,
                amount: parseFloat(document.getElementById("budget-amount").value),
                month: parseInt(document.getElementById("budget-month").value),
                year: parseInt(document.getElementById("budget-year").value)
            };

            try {
                await apiRequest("/api/budgets", "POST", body);
                showToast("Budget saved successfully!");
                setBudgetModal.classList.remove("active");
                setBudgetForm.reset();
                loadDashboardData();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }
}
