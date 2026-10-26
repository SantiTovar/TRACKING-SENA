# ADR-007 · Estado `ENTREGADO` como hito de cierre

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
El flujo tenía 6 hitos y el último era `TRANSPORTE_FINAL` ("Transporte Final (Última Milla)"). La aplicación trataba ese hito como **entregado**: semáforo verde, fuera de los indicadores de "en tránsito" y sin poder avanzar. Pero su nombre dice lo contrario: la mercancía todavía va en camino. No había forma de distinguir "va en el camión hacia la tienda" de "la tienda ya la recibió", que es justo la información que más le importa al cliente de una empresa logística.

## Decisión
Agregar un séptimo hito, **`ENTREGADO` ("Entregado en Tienda")**, que cierra la orden de compra.

| Hito | Significado |
|---|---|
| 6 · `TRANSPORTE_FINAL` | La OC va en tránsito de última milla. **Sigue en tránsito** y puede quedar retrasada |
| 7 · `ENTREGADO` | La tienda confirmó la recepción. Semáforo "entregado", 100 % de avance, todos los hitos completados |

- `ENTREGADO` tiene **0 días** de tránsito configurados: marca un evento, no una etapa con duración. La fecha estimada de entrega no cambia.
- El estado es un **dato** del catálogo `estado_logistico` (una fila nueva), **no un cambio de esquema**: las tablas, las llaves foráneas y la normalización documentadas en el modelo relacional siguen iguales.
- Las bases existentes se actualizan solas al arrancar la aplicación: la siembra agrega la fila nueva de `estado_logistico` y su configuración de tránsito, sin tocar los días que el administrador ya hubiera ajustado.

## Consecuencias
- **A favor:** El semáforo y los indicadores reflejan la realidad: una OC en última milla con la fecha vencida aparece **retrasada**, no entregada.
- **A favor:** El historial registra quién confirmó la entrega y cuándo (auditoría, [ADR-003](ADR-003-auditoria-con-usuario-de-sesion.md)).
- **A favor:** Gracias a [ADR-002](ADR-002-reglas-de-negocio-en-backend.md) el cambio en las reglas se hizo en un solo lugar (`ESTADO_FINAL` en `services/semaforo.py`).
- **En contra:** Las OCs que ya estaban en `TRANSPORTE_FINAL` antes de este cambio pasan a contar como "en tránsito" hasta que alguien registre la entrega. En la base de demo se regeneran los datos, así que no aplica.
- **En contra:** El porcentaje de avance se recalcula sobre 7 hitos (por ejemplo, `TRANSPORTE_INTERNACIONAL` pasa de 40 % a 33 %).
