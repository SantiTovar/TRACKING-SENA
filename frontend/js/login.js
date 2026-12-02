/**
 * Formulario de inicio de sesión.
 */

/**
 * Solo permite volver a una página de esta misma aplicación. Sin esto,
 * `login.html?next=https://sitio-falso.com` mandaría al usuario recién
 * autenticado a otro dominio (open redirect, útil para phishing).
 */
function destinoSeguro(next) {
    const porDefecto = "dashboard.html";
    if (!next) return porDefecto;
    try {
        const url = new URL(next, location.origin);
        if (url.origin !== location.origin) return porDefecto;
        return url.pathname + url.search + url.hash;
    } catch {
        return porDefecto;
    }
}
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
            location.href = destinoSeguro(new URLSearchParams(location.search).get("next"));
        } catch (error) {
            errorBox.textContent = error.message;
            errorBox.classList.remove("d-none");
        }
    });
});
