/**
 * Formulario de inicio de sesión.
 */
document.addEventListener("DOMContentLoaded", () => {
    const form = document.getElementById("form-login");
    const errorBox = document.getElementById("login-error");

    form.addEventListener("submit", async (event) => {
        event.preventDefault();
        errorBox.classList.add("d-none");

        const username = document.getElementById("username").value.trim();
        const password = document.getElementById("password").value;

        try {
            await API.login(username, password);
            const params = new URLSearchParams(location.search);
            location.href = params.get("next") || "dashboard.html";
        } catch (error) {
            errorBox.textContent = error.message;
            errorBox.classList.remove("d-none");
        }
    });
});
