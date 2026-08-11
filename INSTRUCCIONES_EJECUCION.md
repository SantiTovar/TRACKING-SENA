# Guía de Ejecución — TrackOC Empresarial

Este documento describe detalladamente los pasos para iniciar la base de datos y ejecutar el servidor web de la aplicación.

---

## 1. Configuración de la Base de Datos

El sistema soporta dos tipos de bases de datos mediante la variable `DATABASE_URL` en el archivo `.env`:

### Opción A: PostgreSQL (Recomendado para Producción)
Si usas PostgreSQL, asegúrate de cumplir con lo siguiente antes de iniciar el servidor:
1. Tener el servicio de **PostgreSQL** activo en tu computador.
2. Tener creada la base de datos llamada `tracking_sena`. Si no está creada, puedes hacerlo ejecutando en tu consola de PostgreSQL (SQL Shell / pgAdmin):
   ```sql
   CREATE DATABASE tracking_sena;
   ```
3. Verifica que las credenciales en tu archivo `.env` coincidan con tu servidor local. Ejemplo:
   ```env
   DATABASE_URL=postgresql://postgres:12345@localhost:5432/tracking_sena
   ```

### Opción B: SQLite (Recomendado para Pruebas Rápidas sin instalar nada)
Si prefieres no depender de un servidor PostgreSQL externo, puedes usar SQLite (la base de datos se creará automáticamente en un archivo local). Solo debes cambiar la línea en el archivo `.env` por:
```env
DATABASE_URL=sqlite:///../tracking_sena.db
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
Abre tu consola (PowerShell o CMD) y escribe:
```bash
cd "c:\Users\atovar\Desktop\TRACKING SENA"
```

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
