/* ==========================================================================
   SmartExpenseAI - API Helper Utilities
   ========================================================================== */

const API_BASE = "";

function getToken() {
    return localStorage.getItem("smartexpense_token");
}

function getUser() {
    const u = localStorage.getItem("smartexpense_user");
    return u ? JSON.parse(u) : null;
}

function setAuthSession(token, user) {
    localStorage.setItem("smartexpense_token", token);
    localStorage.setItem("smartexpense_user", JSON.stringify(user));
}

function clearAuthSession() {
    localStorage.removeItem("smartexpense_token");
    localStorage.removeItem("smartexpense_user");
}

async function apiRequest(endpoint, method = "GET", body = null, isFormData = false) {
    const token = getToken();
    const headers = {};

    if (token) {
        headers["Authorization"] = `Bearer ${token}`;
    }

    if (!isFormData && body && method !== "GET") {
        headers["Content-Type"] = "application/json";
    }

    const config = {
        method,
        headers,
    };

    if (body) {
        config.body = isFormData ? body : JSON.stringify(body);
    }

    try {
        const response = await fetch(`${API_BASE}${endpoint}`, config);

        if (response.status === 401) {
            clearAuthSession();
            if (!window.location.pathname.includes("login") && !window.location.pathname.includes("register")) {
                window.location.href = "/login";
            }
            throw new Error("Session expired. Please log in again.");
        }

        if (response.status === 204) {
            return null;
        }

        const data = await response.json();
        if (!response.ok) {
            const errorMsg = data.detail || data.message || "An error occurred";
            throw new Error(errorMsg);
        }

        return data;
    } catch (err) {
        console.error(`API Error [${endpoint}]:`, err);
        throw err;
    }
}

function showToast(message, type = "success") {
    let container = document.getElementById("toast-container");
    if (!container) {
        container = document.createElement("div");
        container.id = "toast-container";
        document.body.appendChild(container);
    }

    const toast = document.createElement("div");
    toast.className = `toast toast-${type}`;
    toast.innerText = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

function formatCurrency(amount) {
    return "₹" + Number(amount || 0).toLocaleString("en-IN", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });
}

function formatDate(dateStr) {
    if (!dateStr) return "";
    const d = new Date(dateStr);
    return d.toLocaleDateString("en-IN", { year: "numeric", month: "short", day: "numeric" });
}
