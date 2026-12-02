/**
 * Escapa texto antes de insertarlo con innerHTML, para evitar XSS
 * almacenado con datos que vienen de la base de datos (nombres, observaciones, etc.).
 */
function escapeHtml(value) {
    if (value === null || value === undefined) return "";
    return String(value)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

/**
 * Cliente HTTP compartido para consumir la API REST.
 */
const API = {
    baseUrl: window.location.origin,

    async request(path, options = {}) {
        const url = `${this.baseUrl}${path}`;
        const esFormulario = options.body instanceof FormData;
        const config = {
            ...options,
            // Con FormData el navegador pone el Content-Type (multipart con su boundary).
            headers: esFormulario
                ? { ...options.headers }
                : { "Content-Type": "application/json", ...options.headers },
        };

        const response = await fetch(url, config);
        let data = null;

        try {
            data = await response.json();
        } catch {
            data = null;
        }

        // Sesión vencida en una página protegida: volver al login en vez de mostrar
        // "No autenticado" en cada alerta. Las rutas /api/auth manejan su propio 401.
        if (response.status === 401 && window.AUTH_READY && !path.startsWith("/api/auth/")) {
            const destino = encodeURIComponent(location.pathname + location.search);
            location.href = `login.html?next=${destino}`;
            return new Promise(() => {});
        }

        if (!response.ok) {
            throw new Error(API.mensajeError(data, response.status));
        }

        return data;
    },

    /**
     * Convierte la respuesta de error en un texto para el usuario.
     * Los errores 422 llegan como lista [{loc, msg}]; se unen sus mensajes.
     */
    mensajeError(data, status) {
        const detalle = data?.detail;
        if (Array.isArray(detalle)) {
            return detalle.map((e) => e.msg).join(" · ");
        }
        return detalle || `Error ${status}`;
    },

    get(path) {
        return this.request(path);
    },

    post(path, body) {
        return this.request(path, { method: "POST", body: JSON.stringify(body) });
    },

    patch(path, body) {
        return this.request(path, { method: "PATCH", body: JSON.stringify(body) });
    },

    // Catálogos
    getTiendas: (q) => API.get(`/api/catalogos/tiendas${q ? `?q=${encodeURIComponent(q)}` : ""}`),
    crearTienda: (payload) => API.post("/api/catalogos/tiendas", payload),
    getProveedores: (q) => API.get(`/api/catalogos/proveedores${q ? `?q=${encodeURIComponent(q)}` : ""}`),
    crearProveedor: (payload) => API.post("/api/catalogos/proveedores", payload),
    getConfigTransito: () => API.get("/api/catalogos/config-transito"),
    actualizarConfigTransito: (items) => API.patch("/api/catalogos/config-transito", items),
    getEstados: () => API.get("/api/ordenes/estados"),

    // Órdenes
    getOrdenes: () => API.get("/api/ordenes"),
    crearOrden: (payload) => API.post("/api/ordenes", payload),
    avanzarEstado: (ordenId, payload) =>
        API.patch(`/api/ordenes/${ordenId}/avanzar`, payload),
    registrarEscaneo: (payload) => API.post("/api/ordenes/escaneo", payload),
    getTimeline: (numeroOc) =>
        API.get(`/api/ordenes/numero/${encodeURIComponent(numeroOc)}/timeline`),

    // Autenticación
    login: (username, password) => API.post("/api/auth/login", { username, password }),
    logout: () => API.post("/api/auth/logout", {}),
    me: () => API.get("/api/auth/me"),
    cambiarPassword: (passwordActual, passwordNueva) =>
        API.post("/api/auth/cambiar-password", {
            password_actual: passwordActual,
            password_nueva: passwordNueva,
        }),

    // Dashboard
    getDashboard: () => API.get("/api/dashboard/resumen"),
    getAgrupaciones: () => API.get("/api/dashboard/agrupaciones"),
    crearAgrupacion: (payload) => API.post("/api/dashboard/agrupaciones", payload),
    cargarExcel: (file) => {
        const formData = new FormData();
        formData.append("archivo", file);
        return API.request("/api/dashboard/carga-excel", { method: "POST", body: formData });
    },
};
