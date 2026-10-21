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
 * Presentación del semáforo de entrega. La regla (qué OC está retrasada,
 * en riesgo, etc.) la calcula el backend en `app/services/semaforo.py`;
 * aquí solo se traduce el código que llega en `semaforo` a texto e ícono.
 */
const SEMAFORO = {
    entregado: { label: "Entregado", icon: "🟢" },
    retrasado: { label: "Retrasado", icon: "🔴" },
    riesgo: { label: "Riesgo de retraso", icon: "🟡" },
    proceso: { label: "En proceso", icon: "🔵" },
};

function semaforoInfo(codigo) {
    const info = SEMAFORO[codigo] || SEMAFORO.proceso;
    return { ...info, css: SEMAFORO[codigo] ? codigo : "proceso" };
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
            // Con FormData el navegador pone el Content-Type (multipart + boundary).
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

        // Sesión expirada en una página protegida: volver al login en vez de
        // mostrar "No autenticado" en cada alerta. Login/me manejan su propio 401.
        if (response.status === 401 && window.AUTH_READY && !path.startsWith("/api/auth/")) {
            const destino = encodeURIComponent(location.pathname + location.search);
            location.href = `login.html?next=${destino}`;
            return new Promise(() => {});
        }

        if (!response.ok) {
            const message = data?.detail || `Error ${response.status}`;
            throw new Error(typeof message === "string" ? message : JSON.stringify(message));
        }

        return data;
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
