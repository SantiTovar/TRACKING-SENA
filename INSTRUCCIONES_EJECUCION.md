# Guía de Ejecución — TrackOC Empresarial

Este documento describe detalladamente los pasos para iniciar la base de datos y ejecutar el servidor web de la aplicación.

---

## 1. Configuración de la Base de Datos

El proyecto usa **únicamente PostgreSQL**, en desarrollo, pruebas y producción ([ADR-001](docs/decisiones/ADR-001-postgresql-unico-motor.md)).

1. Instalar PostgreSQL 18 y crear el usuario `trackoc_app` y las bases `tracking_sena` y `tracking_sena_test`, siguiendo la guía [`docs/entorno/instalacion_postgresql_windows.md`](docs/entorno/instalacion_postgresql_windows.md).
2. Copiar `.env.example` como `.env` y poner en `DATABASE_URL` la contraseña real de `trackoc_app`:
   ```env
   DATABASE_URL=postgresql://trackoc_app:<CONTRASEÑA_APP>@localhost:5432/tracking_sena
   ```
3. Verificar que el servicio está activo:
   ```powershell
   Get-Service postgresql-18
   ```

---

## 2. Inicialización Automática

**No necesitas ejecutar scripts manuales para crear las tablas ni cargar la información básica.** 
Al iniciar el servidor, el framework (FastAPI) realiza automáticamente las siguientes tareas:
1. **Creación de tablas:** Genera las estructuras para órdenes de compra, historial, tiendas, proveedores, etc.
2. **Carga Semilla (Seeding):** Inserta automáticamente los catálogos de tiendas iniciales, proveedores iniciales y las configuraciones de tránsito predefinidas.

---

## 3. Pasos para la Ejecución del Servidor

Sigue estos pasos en tu terminal de Windows:

### Paso 1: Ir a la raíz del proyecto
Abre tu consola (PowerShell o CMD) en la carpeta donde está este archivo (la que contiene `backend/`, `frontend/` y `requirements.txt`). Por ejemplo:
```bash
cd "C:\ruta\donde\clonaste\TRACKING SENA"
```

> **Si el `venv` no arranca** (error `No Python at ...`): el entorno virtual guarda la ruta absoluta del Python con que se creó, así que se rompe al mover la carpeta o reinstalar Python. Se arregla recreándolo:
> ```bash
> rmdir /s /q venv
> py -3.12 -m venv venv
> venv\Scripts\python -m pip install -r requirements-dev.txt
> ```

> **Antes de la exposición** confirma que el servicio `postgresql-18` está en estado *Running* (`Get-Service postgresql-18`). Se inicia solo con Windows.

### Paso 2: Activar el entorno virtual (`venv`)
*   **En PowerShell:**
    ```powershell
    .\venv\Scripts\Activate.ps1
    ```
*   **En CMD (Símbolo del sistema):**
    ```cmd
    .\venv\Scripts\activate.bat
    ```

### Paso 3: Entrar a la carpeta backend
```bash
cd backend
```

### Paso 4: Iniciar el servidor
Ejecuta el comando de Uvicorn:
```bash
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

---

## 4. Enlaces de Acceso

Una vez el servidor esté corriendo, abre tu navegador e ingresa a:

*   **Página de Inicio (App completa):** [http://127.0.0.1:8000](http://127.0.0.1:8000)
*   **Panel del Administrador:** [http://127.0.0.1:8000/admin.html](http://127.0.0.1:8000/admin.html)
*   **Seguimiento Público (Tracking):** [http://127.0.0.1:8000/tracking.html](http://127.0.0.1:8000/tracking.html)
*   **Documentación de la API (Swagger):** [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
