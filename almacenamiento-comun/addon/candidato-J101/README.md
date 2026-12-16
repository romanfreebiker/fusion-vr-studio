# LDHconnect V32-J101 — corrección de vínculos y omisiones

Candidato de desarrollo sobre J100 exacto. No modifica Configuración LDH, ESKALA, SIERRA, NESTRA, PEGATINAS ni almacenamiento remoto.

- Después de preparar el paquete y abrir el receptor local, se recuerdan las asignaciones por diseño y materiales habituales del equipo mediante el mismo mecanismo que el envío habitual. Guardar el diseño de Fusion para conservar sus atributos entre sesiones. No se guarda automáticamente una versión de Fusion. No se informa recepción hasta el acuse del navegador.
- «Recordar el primer vínculo» conserva el habitual ya enseñado; «Solo este trabajo» evita cambiar el habitual general; «Usar como habitual» cambia explícitamente el habitual elegible. No se adivina una ficha no reconocida. Si J100 no guardó la selección inicial, puede ser necesario vincularla una última vez. Se preservan las asignaciones de geometrías no visibles, y una omisión confirmada se recuerda para esa geometría del diseño, sin modificar la preferencia habitual global.
- «Sin vincular / omitir» excluye las cantidades y sus cortes de la receta, sin poner la longitud/unidades a cero ni eliminar cuerpos del GLB. La lista visible de omisiones se revisa antes de confirmar. Un concepto vacío, material manual inválido o reparto alternativo incompleto no se puede enviar. En compuesto, la omisión requiere procedencia comprobada y al menos un material por modelo; siguen vigentes las restricciones geométricas y de Stock.
- **Probar envío completo (local)** recibe materiales y planos, con o sin la casilla de 3D. **Enviar a LDH (solo receta)** sigue abriendo Configuración habitual; todavía no recibe los planos del piloto. El nuevo envío local no guarda conceptos en la nube.

## Ensayo
Conservar J100 y J99. Detener addon, sustituir solo PY principal y reiniciar. En un diseño ficticio con varios perfiles y una chapa doblada: vincular un perfil, dejar pendientes sin vincular con cantidades originales, confirmar y probar local; comprobar lista de omisiones, materiales recibidos y PDF. Cerrar y reabrir Despiece, comprobar memoria. Repetir con/sin 3D usando el mismo botón local, probar también esquema compuesto elegible. Restaurar J100 o J99 si hay errores; no modificar planos.py ni archivos de otros módulos.

Reproducir: `python3 build.py --base ../candidato-J100/LDHconnectV2.py`; `python3 -m py_compile LDHconnectV2.py`; `python3 test_candidate.py`. Las pruebas ejecutan las funciones reales de la receta con objetos Fusion simulados; falta prueba visual/Fusion real.

SHA-256 candidato: `7753e575d3709dd7b14dbbd31dc20a6137deda4b5929a113098c09dbff10a73e`.
