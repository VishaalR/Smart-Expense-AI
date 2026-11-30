/* ==========================================================================
   SmartExpenseAI - Transactions Page Logic
   ========================================================================== */

let currentPage = 1;
const limit = 15;

document.addEventListener("DOMContentLoaded", () => {
    if (!getToken()) return;

    loadTransactions();
    setupFilterListeners();
    setupAddEditModals();
});

async function loadTransactions() {
    const type = document.getElementById("filter-type").value;
    const category = document.getElementById("filter-category").value;
    const search = document.getElementById("filter-search").value.trim();

    let query = `/api/transactions?page=${currentPage}&limit=${limit}`;
    if (type) query += `&type=${encodeURIComponent(type)}`;
    if (category) query += `&category=${encodeURIComponent(category)}`;
    if (search) query += `&search=${encodeURIComponent(search)}`;

    try {
        const res = await apiRequest(query);
        renderTransactionsTable(res.transactions);
        renderPagination(res.total, res.page, limit);
    } catch (err) {
        showToast(err.message, "error");
    }
}

function renderTransactionsTable(transactions) {
    const tbody = document.getElementById("transactions-tbody");
    if (!tbody) return;

    if (!transactions || transactions.length === 0) {
        tbody.innerHTML = `<tr><td colspan="7" style="text-align:center; color: var(--text-muted); padding: 3rem;">No transactions found matching criteria.</td></tr>`;
        return;
    }

    tbody.innerHTML = transactions.map(t => {
        const isInc = t.type === "INCOME";
        const amtClass = isInc ? "amount-income" : "amount-expense";
        const sign = isInc ? "+" : "-";
        return `
            <tr>
                <td>${formatDate(t.transaction_date)}</td>
                <td><strong>${t.category}</strong></td>
                <td>${t.description || '<span style="color:var(--text-dim)">-</span>'}</td>
                <td><span class="badge ${isInc ? 'badge-success' : 'badge-danger'}">${t.type}</span></td>
                <td><span class="badge badge-info">${t.payment_method}</span></td>
                <td class="${amtClass}">${sign}${formatCurrency(t.amount)}</td>
                <td>
                    <button class="btn-secondary" style="padding: 0.3rem 0.6rem; font-size: 0.8rem;" onclick="openEditModal(${t.id})">Edit</button>
                    <button class="btn-danger" style="padding: 0.3rem 0.6rem; font-size: 0.8rem;" onclick="deleteTx(${t.id})">Delete</button>
                </td>
            </tr>
        `;
    }).join("");
}

function renderPagination(total, page, limit) {
    const totalPages = Math.ceil(total / limit) || 1;
    document.getElementById("page-info").innerText = `Page ${page} of ${totalPages} (${total} total records)`;

    const prevBtn = document.getElementById("btn-prev-page");
    const nextBtn = document.getElementById("btn-next-page");

    prevBtn.disabled = page <= 1;
    nextBtn.disabled = page >= totalPages;

    prevBtn.onclick = () => {
        if (currentPage > 1) {
            currentPage--;
            loadTransactions();
        }
    };

    nextBtn.onclick = () => {
        if (currentPage < totalPages) {
            currentPage++;
            loadTransactions();
        }
    };
}

function setupFilterListeners() {
    const typeSelect = document.getElementById("filter-type");
    const catSelect = document.getElementById("filter-category");
    const searchInput = document.getElementById("filter-search");

    const onFilterChange = () => {
        currentPage = 1;
        loadTransactions();
    };

    typeSelect.addEventListener("change", onFilterChange);
    catSelect.addEventListener("change", onFilterChange);
    searchInput.addEventListener("input", debounce(onFilterChange, 400));
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

async function openEditModal(txId) {
    try {
        const tx = await apiRequest(`/api/transactions/${txId}`);
        document.getElementById("edit-tx-id").value = tx.id;
        document.getElementById("edit-tx-type").value = tx.type;
        document.getElementById("edit-tx-amount").value = tx.amount;
        document.getElementById("edit-tx-category").value = tx.category;
        document.getElementById("edit-tx-desc").value = tx.description || "";
        document.getElementById("edit-tx-date").value = tx.transaction_date;
        document.getElementById("edit-tx-pm").value = tx.payment_method;

        document.getElementById("modal-edit-tx").classList.add("active");
    } catch (err) {
        showToast(err.message, "error");
    }
}

async function deleteTx(txId) {
    if (!confirm("Are you sure you want to delete this transaction?")) return;
    try {
        await apiRequest(`/api/transactions/${txId}`, "DELETE");
        showToast("Transaction deleted");
        loadTransactions();
    } catch (err) {
        showToast(err.message, "error");
    }
}

function setupAddEditModals() {
    // Edit form
    const editForm = document.getElementById("form-edit-tx");
    const closeEdit = document.getElementById("close-edit-tx");
    const editModal = document.getElementById("modal-edit-tx");

    if (closeEdit && editModal) {
        closeEdit.addEventListener("click", () => editModal.classList.remove("active"));
    }

    if (editForm) {
        editForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const id = document.getElementById("edit-tx-id").value;
            const body = {
                type: document.getElementById("edit-tx-type").value,
                amount: parseFloat(document.getElementById("edit-tx-amount").value),
                category: document.getElementById("edit-tx-category").value,
                description: document.getElementById("edit-tx-desc").value,
                transaction_date: document.getElementById("edit-tx-date").value,
                payment_method: document.getElementById("edit-tx-pm").value
            };

            try {
                await apiRequest(`/api/transactions/${id}`, "PUT", body);
                showToast("Transaction updated successfully");
                editModal.classList.remove("active");
                loadTransactions();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }

    // Add Form
    const addBtn = document.getElementById("btn-add-tx-page");
    const addModal = document.getElementById("modal-add-tx");
    const closeAdd = document.getElementById("close-add-tx");
    const addForm = document.getElementById("form-add-tx");

    if (addBtn && addModal) {
        addBtn.addEventListener("click", () => addModal.classList.add("active"));
        if (closeAdd) closeAdd.addEventListener("click", () => addModal.classList.remove("active"));
    }

    if (addForm) {
        addForm.addEventListener("submit", async (e) => {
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
                showToast("Transaction created successfully!");
                addModal.classList.remove("active");
                addForm.reset();
                loadTransactions();
            } catch (err) {
                showToast(err.message, "error");
            }
        });
    }
}
