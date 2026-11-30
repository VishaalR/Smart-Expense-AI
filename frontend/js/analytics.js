/* ==========================================================================
   SmartExpenseAI - Analytics & AI Insights Logic
   ========================================================================== */

let analyticsTrendChart = null;
let analyticsCategoryChart = null;

document.addEventListener("DOMContentLoaded", () => {
    if (!getToken()) return;

    loadAnalyticsPage();
});

async function loadAnalyticsPage() {
    try {
        // 1. Summary
        const summary = await apiRequest("/api/analytics/summary");
        document.getElementById("ana-income").innerText = formatCurrency(summary.total_income);
        document.getElementById("ana-expense").innerText = formatCurrency(summary.total_expense);
        document.getElementById("ana-balance").innerText = formatCurrency(summary.net_balance);
        document.getElementById("ana-savings-rate").innerText = `${summary.savings_rate.toFixed(1)}%`;

        // 2. Trend Chart
        const trendData = await apiRequest("/api/analytics/monthly-trend?months=12");
        renderAnalyticsTrendChart(trendData);

        // 3. Category Breakdown Chart
        const catData = await apiRequest("/api/analytics/category-breakdown");
        renderAnalyticsCategoryChart(catData);

        // 4. AI Insights Cards
        const insights = await apiRequest("/api/analytics/insights");
        renderInsightsList(insights);

        // 5. Anomaly Detection List
        const anomalies = await apiRequest("/api/analytics/anomalies");
        renderAnomaliesList(anomalies);

    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderAnalyticsTrendChart(trendData) {
    const ctx = document.getElementById("analyticsTrendChart");
    if (!ctx) return;

    const labels = trendData.map(d => d.month);
    const incomeSeries = trendData.map(d => d.income);
    const expenseSeries = trendData.map(d => d.expense);
    const savingsSeries = trendData.map(d => d.savings);

    if (analyticsTrendChart) analyticsTrendChart.destroy();

    analyticsTrendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Income',
                    data: incomeSeries,
                    borderColor: '#10b981',
                    backgroundColor: 'rgba(16, 185, 129, 0.1)',
                    fill: true,
                    tension: 0.3
                },
                {
                    label: 'Expense',
                    data: expenseSeries,
                    borderColor: '#ef4444',
                    backgroundColor: 'rgba(239, 68, 68, 0.1)',
                    fill: true,
                    tension: 0.3
                },
                {
                    label: 'Net Savings',
                    data: savingsSeries,
                    borderColor: '#6366f1',
                    borderDash: [5, 5],
                    fill: false,
                    tension: 0.3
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

function renderAnalyticsCategoryChart(catData) {
    const ctx = document.getElementById("analyticsCategoryChart");
    if (!ctx) return;

    if (!catData || catData.length === 0) return;

    const labels = catData.map(c => c.category);
    const data = catData.map(c => c.amount);
    const colors = [
        '#6366f1', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6',
        '#0ea5e9', '#ec4899', '#14b8a6', '#f97316', '#64748b'
    ];

    if (analyticsCategoryChart) analyticsCategoryChart.destroy();

    analyticsCategoryChart = new Chart(ctx, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Category Total (₹)',
                data: data,
                backgroundColor: colors.slice(0, labels.length),
                borderRadius: 6
            }]
        },
        options: {
            indexAxis: 'y',
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                x: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } },
                y: { ticks: { color: '#94a3b8' }, grid: { color: 'rgba(255,255,255,0.05)' } }
            }
        }
    });
}

function renderInsightsList(insights) {
    const container = document.getElementById("insights-container");
    if (!container) return;

    if (!insights || insights.length === 0) {
        container.innerHTML = `<div style="color: var(--text-muted); padding: 1.5rem;">No financial insights available. Record more transactions to see patterns.</div>`;
        return;
    }

    container.innerHTML = insights.map(i => {
        let alertClass = "alert-info";
        let icon = "💡";
        if (i.type === "warning") {
            alertClass = "alert-warning";
            icon = "⚠️";
        } else if (i.type === "positive") {
            alertClass = "alert-info";
            icon = "🎉";
        }

        return `
            <div class="alert ${alertClass}" style="margin-bottom: 1rem;">
                <span style="font-size: 1.4rem;">${icon}</span>
                <div>
                    <h4 style="font-weight: 700; margin-bottom: 0.2rem;">${i.title}</h4>
                    <p style="font-size: 0.9rem; opacity: 0.9;">${i.description}</p>
                </div>
            </div>
        `;
    }).join("");
}

function renderAnomaliesList(anomalies) {
    const container = document.getElementById("anomalies-container");
    if (!container) return;

    if (!anomalies || anomalies.length === 0) {
        container.innerHTML = `
            <div style="background: rgba(16, 185, 129, 0.1); border: 1px solid rgba(16, 185, 129, 0.2); padding: 1.25rem; border-radius: 12px; color: #34d399; font-size: 0.95rem;">
                ✅ <strong>No unusual spending detected.</strong> All recent transaction amounts are within normal historical ranges.
            </div>
        `;
        return;
    }

    container.innerHTML = anomalies.map(a => `
        <div style="background: rgba(239, 68, 68, 0.1); border: 1px solid rgba(239, 68, 68, 0.25); padding: 1.25rem; border-radius: 12px; margin-bottom: 1rem; color: #f87171;">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 0.4rem;">
                <span style="font-weight: 700; font-size: 1.05rem;">⚡ Unusual Spending Flagged</span>
                <span class="badge badge-danger">${formatDate(a.date)}</span>
            </div>
            <p style="font-size: 0.95rem; margin-bottom: 0.4rem; color: var(--text-main);">${a.message}</p>
            <div style="font-size: 0.85rem; color: var(--text-muted);">
                Transaction ID: #${a.transaction_id} | Description: ${a.description}
            </div>
        </div>
    `).join("");
}
