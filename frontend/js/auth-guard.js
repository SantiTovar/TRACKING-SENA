/**
 * Guardián de sesión para páginas protegidas (admin.html, dashboard.html).
 *
 * Expone `window.AUTH_READY`, una promesa que:
 *  - se resuelve con el usuario si hay sesión válida, o
 *  - nunca se resuelve si no la hay (la página ya está navegando a login.html).
 * El script de cada página debe hacer `await window.AUTH_READY;` antes de
 * pedir datos, para no disparar peticiones que de todos modos van a fallar
 * con 401 mientras se confirma la sesión.
 */
window.AUTH_READY = (async () => {
    try {
        const usuario = await API.me();
        renderAuthStatus(usuario);
        return usuario;
    } catch (error) {
        const destino = encodeURIComponent(location.pathname + location.search);
        location.href = `login.html?next=${destino}`;
        return new Promise(() => {}); // se queda pendiente: la página ya está navegando
    }
})();

function renderAuthStatus(usuario) {
    const container = document.getElementById("auth-status-item");
    if (!container) return;

    const esNavOscura = document.querySelector(".dash-nav-links") !== null;
    if (esNavOscura) {
        container.innerHTML = `<a href="#" id="btn-logout" title="${escapeHtml(usuario.nombre_completo)}">Cerrar sesión</a>`;
    } else {
        container.innerHTML = `
            <span class="navbar-text me-2 small text-secondary">${escapeHtml(usuario.nombre_completo)}</span>
            <button id="btn-logout" type="button" class="btn btn-sm btn-outline-secondary">Cerrar sesión</button>`;
    }

    document.getElementById("btn-logout").addEventListener("click", async (event) => {
        event.preventDefault();
        try {
            await API.logout();
        } finally {
            location.href = "login.html";
        }
    });
}
