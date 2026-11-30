/* ==========================================================================
   SmartExpenseAI - Authentication Module
   ========================================================================== */

document.addEventListener("DOMContentLoaded", () => {
    // Check if user is already logged in on login/register pages
    const token = getToken();
    const currentPath = window.location.pathname;

    if (token && (currentPath.includes("login") || currentPath.includes("register") || currentPath === "/")) {
        window.location.href = "/dashboard";
        return;
    }

    // Register Form Handler
    const registerForm = document.getElementById("register-form");
    if (registerForm) {
        registerForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const name = document.getElementById("name").value.trim();
            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const confirmPassword = document.getElementById("confirm_password").value;
            const alertBox = document.getElementById("auth-alert");

            if (password !== confirmPassword) {
                alertBox.className = "alert alert-danger";
                alertBox.innerText = "Passwords do not match!";
                alertBox.style.display = "block";
                return;
            }

            try {
                await apiRequest("/api/auth/register", "POST", { name, email, password });
                showToast("Account created successfully! Please log in.");
                setTimeout(() => {
                    window.location.href = "/login";
                }, 1200);
            } catch (err) {
                alertBox.className = "alert alert-danger";
                alertBox.innerText = err.message;
                alertBox.style.display = "block";
            }
        });
    }

    // Login Form Handler
    const loginForm = document.getElementById("login-form");
    if (loginForm) {
        loginForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const email = document.getElementById("email").value.trim();
            const password = document.getElementById("password").value;
            const alertBox = document.getElementById("auth-alert");

            try {
                const res = await apiRequest("/api/auth/login", "POST", { email, password });
                setAuthSession(res.access_token, res.user);
                showToast("Logged in successfully!");
                setTimeout(() => {
                    window.location.href = "/dashboard";
                }, 800);
            } catch (err) {
                alertBox.className = "alert alert-danger";
                alertBox.innerText = err.message;
                alertBox.style.display = "block";
            }
        });
    }

    // Render User Header Profile
    const userProfileEl = document.getElementById("user-profile");
    if (userProfileEl) {
        const user = getUser();
        if (user) {
            userProfileEl.innerHTML = `
                <div class="user-profile-badge">
                    <div class="user-avatar">${user.name.charAt(0).toUpperCase()}</div>
                    <span>${user.name}</span>
                    <button class="btn-logout" id="btn-logout" title="Logout">Logout</button>
                </div>
            `;
            document.getElementById("btn-logout").addEventListener("click", () => {
                clearAuthSession();
                showToast("Logged out successfully");
                setTimeout(() => window.location.href = "/login", 500);
            });
        }
    }
});
