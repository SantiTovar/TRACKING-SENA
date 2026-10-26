# ADR-003 · El autor de cada hito es el usuario de la sesión

- **Estado:** Aceptada
- **Fecha:** 2026-10-21

## Contexto
La tabla `historial_tracking` registra quién avanzó cada OC, pero ese valor llegaba en el cuerpo de la petición (`usuario` en `EstadoUpdate` y `EscaneoRequest`). Cualquier usuario autenticado podía registrar un hito a nombre de otra persona: se comprobó enviando `"usuario": "gerente_general"`. Un historial que se puede falsificar no sirve como auditoría.

## Decisión
Se eliminó el campo `usuario` de las peticiones. Las rutas toman el autor de `get_current_user` (el usuario de la cookie de sesión) y lo pasan a los servicios. La carga masiva por Excel también registra al usuario que la ejecutó.

Además, el endpoint público de tracking ya no expone qué cuenta interna registró cada hito.

## Consecuencias
- **A favor:** El historial es una auditoría confiable: el autor no lo controla el cliente.
- **A favor:** Cubierto por `test_historial_registra_al_usuario_de_la_sesion` y `test_timeline_publico_no_expone_usuarios_internos`.
- **Nota:** Si un cliente sigue enviando `usuario`, Pydantic lo ignora, así que no se rompen integraciones anteriores.
