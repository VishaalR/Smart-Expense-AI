/* ==========================================================================
   SmartExpenseAI - ML Expense Prediction Page Logic
   ========================================================================== */

let predComparisonChart = null;

document.addEventListener("DOMContentLoaded", () => {
    if (!getToken()) return;

    loadPredictionDetails();

    const retrainBtn = document.getElementById("btn-retrain-ml");
    if (retrainBtn) {
        retrainBtn.addEventListener("click", async () => {
            retrainBtn.disabled = true;
            retrainBtn.innerText = "Training Model...";
            try {
                const res = await apiRequest("/api/predictions/generate", "POST");
                showToast("ML Model retrained successfully!");
                renderPredictionView(res);
            } catch (err) {
                showToast(err.message, "error");
            } finally {
                retrainBtn.disabled = false;
                retrainBtn.innerText = "🔄 Retrain ML Model Now";
            }
        });
    }
});

async function loadPredictionDetails() {
    try {
        const pred = await apiRequest("/api/predictions/latest");
        renderPredictionView(pred);
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderPredictionView(pred) {
    const statusContainer = document.getElementById("pred-status-card");
    if (!statusContainer) return;

    if (pred.status === "insufficient_data") {
        statusContainer.innerHTML = `
            <div class="card" style="border-left: 4px solid #f59e0b; padding: 2rem;">
                <div style="display: flex; gap: 1rem; align-items: flex-start;">
                    <span style="font-size: 2.5rem;">⚠️</span>
                    <div>
                        <h3 style="font-size: 1.3rem; font-weight: 700; color: #fbbf24;">Insufficient Historical Data</h3>
                        <p style="color: var(--text-muted); margin-top: 0.5rem; font-size: 1rem; line-height: 1.5;">
                            ${pred.message}
                        </p>
                        <div style="margin-top: 1.25rem; font-size: 0.9rem; background: rgba(255,255,255,0.05); padding: 0.75rem 1rem; border-radius: 8px;">
                            Current recorded history: <strong>${pred.training_months} months</strong> (Required: 3+ complete months)
                        </div>
                    </div>
                </div>
            </div>
        `;
        document.getElementById("pred-metrics-grid").style.display = "none";
        document.getElementById("pred-charts-card").style.display = "none";
        return;
    }

    // Show active prediction details
    document.getElementById("pred-metrics-grid").style.display = "grid";
    document.getElementById("pred-charts-card").style.display = "block";

    let badgeClass = "badge-success";
    if (pred.reliability === "Limited") badgeClass = "badge-warning";

    statusContainer.innerHTML = `
        <div class="card" style="background: linear-gradient(135deg, rgba(30,41,59,0.9) 0%, rgba(15,23,42,0.95) 100%); border: 1px solid rgba(99,102,241,0.4);">
            <div style="display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 1rem;">
                <div>
                    <span class="badge ${badgeClass}" style="margin-bottom: 0.5rem;">${pred.reliability} Reliability</span>
                    <h2 style="font-size: 2rem; font-weight: 700; color: var(--text-main); margin-top: 0.2rem;">
                        Target Month (${pred.prediction_month}): <span style="color: #818cf8;">${formatCurrency(pred.predicted_expense)}</span>
                    </h2>
                    <p style="color: var(--text-muted); margin-top: 0.4rem; font-size: 0.95rem;">
                        ${pred.confidence_status} Trained on <strong>${pred.training_months} complete historical months</strong>.
                    </p>
                </div>
            </div>
        </div>
    `;

    // Populate Metrics Cards
    document.getElementById("val-model-name").innerText = pred.model_name || "N/A";
    document.getElementById("val-mae").innerText = `₹${pred.mae ? pred.mae.toLocaleString() : 0}`;
    document.getElementById("val-rmse").innerText = `₹${pred.rmse ? pred.rmse.toLocaleString() : 0}`;
    document.getElementById("val-r2").innerText = `${pred.r2 !== undefined ? pred.r2.toFixed(2) : 0}`;

    // Render Historical vs Predicted Comparison Chart
    renderPredictionChart(pred);

    // Feature Importances
    renderFeatureImportances(pred.feature_importances);
}

async function renderPredictionChart(pred) {
    const ctx = document.getElementById("predictionChart");
    if (!ctx) return;

    const trendData = await apiRequest("/api/analytics/monthly-trend?months=12");
    const labels = trendData.map(d => d.month);
    const expenseSeries = trendData.map(d => d.expense);

    labels.push(`${pred.prediction_month} (Predicted)`);
    const forecastSeries = Array(expenseSeries.length).fill(null);
    forecastSeries.push(pred.predicted_expense);

    if (predComparisonChart) predComparisonChart.destroy();

    predComparisonChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: 'Historical Expense (₹)',
                    data: [...expenseSeries, null],
                    borderColor: '#6366f1',
                    backgroundColor: 'rgba(99, 102, 241, 0.15)',
                    fill: true,
                    tension: 0.2
                },
                {
                    label: 'ML Forecasted Expense (₹)',
                    data: [...expenseSeries.slice(-1), pred.predicted_expense],
                    borderColor: '#ec4899',
                    borderDash: [6, 6],
                    pointBackgroundColor: '#ec4899',
                    pointRadius: 6,
                    fill: false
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

function renderFeatureImportances(importances) {
    const container = document.getElementById("feature-importances-container");
    if (!container) return;

    if (!importances || Object.keys(importances).length === 0) {
        container.innerHTML = `<p style="color: var(--text-muted); font-size: 0.9rem;">Feature importances are evaluated during Random Forest model training.</p>`;
        return;
    }

    const readableNames = {
        "prev_expense": "Previous Month Total Expense",
        "rolling_3_avg": "Rolling 3-Month Average Expense",
        "rolling_3_std": "Rolling 3-Month Expense Volatility",
        "prev_tx_count": "Monthly Transaction Frequency",
        "prev_avg_tx": "Average Transaction Size",
        "prev_income": "Monthly Income Level",
        "savings_rate": "Monthly Savings Ratio",
        "prev_food": "Food Spending Trend",
        "prev_shopping": "Shopping Spending Trend",
        "prev_transport": "Transport Spending Trend",
        "prev_utilities": "Utilities Spending Trend"
    };

    const entries = Object.entries(importances).sort((a, b) => b[1] - a[1]);
    container.innerHTML = entries.map(([key, val]) => {
        const name = readableNames[key] || key;
        const pct = (val * 100).toFixed(1);
        return `
            <div style="margin-bottom: 0.8rem;">
                <div style="display: flex; justify-content: space-between; font-size: 0.88rem; color: var(--text-muted); margin-bottom: 0.3rem;">
                    <span>${name}</span>
                    <span><strong>${pct}%</strong> impact</span>
                </div>
                <div class="progress-bar-bg" style="height: 6px;">
                    <div class="progress-bar-fill" style="width: ${pct}%;"></div>
                </div>
            </div>
        `;
    }).join("");
}
