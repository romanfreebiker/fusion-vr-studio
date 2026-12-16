# CONTINUIDAD — LDH / ESKALA
Actualizado: 16/12/2026. Registro canónico. Actualizar antes y después de cada operación, sin esperar aviso de cuota.
## Objetivo
Almacenamiento privado común Cloudflare R2 para planos y GLB de LDH/ESKALA, sin duplicados. Migrar Drive y almacenamiento de ESKALA con verificación, adaptar LDHconnect J97 para ambos destinos, integrar planos y visor 3D en conceptos y consulta en OT/fabricación. Requisitos detallados en REQUISITOS.md.
## Último punto comprobado
- Respaldos Git: rama respaldo-20261216-antes-almacenamiento-comun en LDH (4f34149d9c83150f6d09326d85d62a20516052c8), ESKALA (46680061f4aff2e5fc73f120d098598823e796c1) y NEXO (82dceae41b5913885e36951eacab979157ae1397). No son respaldos de datos externos.
- Desarrollo aislado: desarrollo-almacenamiento-comun-r1 en romanfreebiker/fusion-vr-studio y tallermantenimiento/GESTION-TALLER-V2.
- ESKALA: núcleo R1 y esquema D1 de reserva de cuota en almacenamiento-comun/. Commit de pruebas 79463b42be1180343c4f84a020af9d4030f0a1ad. 13 comprobaciones básicas ejecutadas y superadas; el entorno no tenía crypto, por lo que las pruebas de hash, D1/R2 reales, concurrencia, integridad, acceso y recuperación siguen pendientes. No hay rutas HTTP ni despliegue. Cargas desactivadas por defecto.
- LDH: requisitos registrados (d68eea6497771bb1781ba37db0a0e172348ad517). Sin cambios operativos.
- Addon: J97 aprobado; pendiente de adaptación. Confirmar copia y código actual antes de modificar.
## Próxima tarea (PENDIENTE)
Verificar acceso a la cuenta Cloudflare y cuota/facturación de R2. Comprobar si existe ya un bucket ldh-assets para evitar duplicados. No se ha verificado su existencia ni creado por esta sesión. El acceso disponible por GitHub no ofrece administración R2; los workflows existentes están destinados al Worker de IA. No activar gastos sin autorización. Preparar almacenamiento Standard privado y entorno de pruebas D1 separado, con escrituras desactivadas hasta verificar límites y permisos. Si no hay acceso, registrar el bloqueo sin afirmar que se creó ningún recurso.
## Plantilla de actualización
Fecha/hora, estado (PENDIENTE / EN CURSO / VERIFICADO / BLOQUEADO), objetivo inmediato, repo/rama/commit, respaldo, recursos y archivos afectados, resultado real, pruebas ejecutadas/pendientes, próximo paso y reversión. Guardar antes y después de cada paso pequeño.

## 16/12/2026 05:44 UTC — EN CURSO — Pruebas aisladas del núcleo R1
- Alcance y retorno: ESKALA `desarrollo-almacenamiento-comun-r1`, punto `0856a5f7cab33fecb99fb65523e59f44c5b6a8e3`. LDH comprobado en `6d9786dd893a31357f24ad504f43b6bbd59a5880`. Ambos árboles limpios y alineados con sus ramas remotas. GitHub Pages sirve `main` en ambos repositorios, sin despliegues GitHub asociados a la rama de desarrollo.
- Cloudflare: no hay conector administrativo, Wrangler autenticado ni credenciales de Cloudflare configuradas en este entorno. La existencia de `ldh-assets`, la cuota y la facturación siguen sin verificar. No se realizará ninguna operación externa. Reversión de este paso mediante revert del commit de pruebas en la rama de desarrollo.
- Operación prevista: agregar una prueba reproducible con Miniflare y datos sintéticos en `almacenamiento-comun/`, con dependencias de desarrollo aisladas. Probar esquema D1, bucket simulado, deduplicación, concurrencia de cuota, lectura por referencia y reserva tras fallo. Las cuatro pruebas unitarias originales, incluida SHA-256, pasan con Node 24.22.3. Próxima comprobación: ejecutar las pruebas de integración y registrar los fallos reales antes de corregirlos.

## 16/12/2026 05:47 UTC — VERIFICADO EN LOCAL — Esquema y núcleo R1
- `npm test` con Node 24.22.3 y Miniflare 5.20261208.1 pasó 9 pruebas: 4 unitarias y 5 con D1/R2 simulados. Incluye SHA-256, escrituras desactivadas de inicio, referencia LDH/ESKALA compartiendo objeto, revisiones separadas, cuota concurrente, deduplicación concurrente y reserva después de un fallo R2. El primer intento del banco de pruebas cortaba un trigger SQL por su punto y coma interno (5 fallos de instalación); se corrigió el banco sin cambiar el esquema.
- Respaldos Git verificados en ambos repositorios y en `romanfreebiker/nexo`, con los tres commits del punto original. `wrangler whoami` confirma «You are not authenticated». La existencia del bucket, facturación/cuotas, permisos de usuarios, restauración y D1/R2 remotos siguen pendientes.
- Próxima revisión local: comprobar la integridad de los bytes frente a metadatos declarados. Cloudflare continúa bloqueado. Reversión de este paso mediante revert del commit de pruebas en desarrollo.

## 16/12/2026 05:48 UTC — EN CURSO — Integridad de los objetos R2
- ESKALA `desarrollo-almacenamiento-comun-r1`, punto de retorno `5d17891`. Antes del cambio, `core.mjs` solo comprueba tamaño y metadato personalizado SHA-256; reutiliza un objeto `ready` sin consultar R2. Una carga/sustitución defectuosa de igual tamaño puede pasar esa verificación.
- Archivos previstos: `core.mjs` y `core.integration.test.mjs`. Enviar SHA-256 como checksum nativo de R2, comprobar el devuelto al leer y reutilizar y mantener la reserva si falla la comprobación. Validar rechazo de bytes sustituidos de igual tamaño y de un objeto ausente. Ningún acceso a Cloudflare ni mutación de recursos. Reversión mediante revert del commit de integridad. Próxima comprobación: pruebas completas con el emulador y sincronización del resultado.

## 16/12/2026 05:49 UTC — VERIFICADO EN LOCAL — Checksum SHA-256 de R2
- `npm test` pasó 11 de 11. El núcleo pide a R2 validar SHA-256 al escribir y comprueba su checksum nativo antes de marcar `ready`, leer o reutilizar. Un objeto sustituido por bytes distintos del mismo tamaño falla incluso si conserva el metadato personalizado. Un objeto ausente tampoco se reutiliza. Un objeto previo sin checksum no se promociona y conserva su reserva.
- Miniflare con datos sintéticos. Sin cambios de infraestructura ni pruebas en la cuenta. Las referencias Git y la indisponibilidad de acceso de Cloudflare siguen como en el paso anterior.
- Próxima tarea local: recuperar una escritura R2 confirmada por checksum cuando se interrumpe la actualización de D1. Reversión mediante revert del commit de integridad en desarrollo.

## 16/12/2026 05:50 UTC — EN CURSO — Recuperar escrituras R2 interrumpidas
- ESKALA `desarrollo-almacenamiento-comun-r1`, punto de retorno `d324e9a`. Archivos previstos: `core.mjs` y `core.integration.test.mjs`. Una interrupción entre R2 y D1 puede dejar un objeto válido reservado en `pending`.
- Añadir reconciliación interna y explícita por hash, sin rutas ni limpieza. Promover únicamente si el tamaño y ambos SHA-256 coinciden. Dejar intactos los casos sin objeto o con integridad incorrecta. Simular pérdida de confirmación y dos reintentos concurrentes. No se toca ninguna cuenta ni dato real. Reversión mediante revert del commit de reconciliación. Próxima comprobación: pruebas y confirmación de los cambios en GitHub.

## 16/12/2026 05:51 UTC — VERIFICADO EN LOCAL — Recuperación de escrituras interrumpidas
- `npm test` pasó 13 de 13. Dos reintentos de reconciliación recuperan el mismo objeto con una sola reserva. Los objetos ausentes o alterados mantienen su reserva y no admiten referencias. Los objetos ajenos al registro se ignoran. El método es interno, sin rutas ni limpieza. Datos sintéticos en Miniflare. Reversión mediante revert del commit de reconciliación en desarrollo.

## 16/12/2026 05:51 UTC — BLOQUEADO — Verificación remota de Cloudflare
- Confirmado: `wrangler whoami` devuelve que no hay sesión autenticada. Sin acceso administrativo se desconoce si `ldh-assets` ya existe, su clase y configuración de acceso, la capacidad libre de la cuenta y sus operaciones/clases de facturación. No hay constancia de que se haya creado ningún recurso desde esta rama. GitHub Pages continúa en `main`. Sin cambios en producción, datos reales o J97.
- Para retomar, comprobar primero en modo lectura la cuenta autorizada, el inventario de R2/D1 y el consumo/facturación global de R2, incluidos otros buckets y operaciones. Contrastar si existe `ldh-assets` y si hay un D1 dedicado a pruebas antes de proponer altas. Guardar identificadores no sensibles, restricciones y punto de retorno en este registro antes de tocar configuración. Después verificar de forma aislada las escrituras y permisos previstos con datos ficticios. Mantener escrituras desactivadas hasta verificar límites y permisos.

## 16/12/2026 06:20 UTC — VERIFICADO EN PANEL / BLOQUEADO PARA R2 — Inventario Cloudflare
- Inspección de solo lectura con sesión autenticada en el panel de la cuenta del proyecto (terminación `4402d1`). Punto de retorno de Git `5783dc75219278ab24810dc2458b9edd9c554717`; solo se actualiza este registro.
- R2 muestra «Activate R2» y el nivel gratuito mensual Standard anunciado por el panel: 10 GB-mes, un millón de operaciones de clase A y diez millones de clase B, con cobro por exceso. El panel no muestra el inventario ni el consumo de R2. No se pudo confirmar `ldh-assets` ni la cuota efectiva. La activación queda pendiente de una decisión explícita porque habilitaría un servicio con posibles cargos.
- D1 muestra dos bases, `nexo-db` y `eskala-permisos`, y un uso total de 425,98 kB de 5 GB al consultar. No figura una base específica de pruebas para almacenamiento común. No se usaron las bases existentes para ninguna prueba.
- No se pulsó Activar R2 ni se creó o modificó ningún recurso. Siguiente comprobación: tras decidir sobre la activación, comprobar inventario, facturación y límites efectivos antes de crear recursos de pruebas separados o habilitar escrituras. No requiere reversión de infraestructura.

## 16/12/2026 06:28 UTC — EN CURSO — Preparación con coste cero
- El usuario autoriza únicamente servicios sin cargos. R2 Standard ofrece una franquicia con facturación por exceso; el panel no mostró un corte automático a coste cero. R2, `ldh-assets` y las escrituras asociadas quedan fuera de esta operación.
- ESKALA `desarrollo-almacenamiento-comun-r1`, punto de retorno `5a476666dca8ebe159285bb26f8e38ca4d4d5718`. Cuenta Cloudflare terminada en `4402d1`. Estado previo: dos D1 existentes (`nexo-db`, `eskala-permisos`), 425,98 kB de 5 GB y límites duros visibles. Confirmar de nuevo Workers Free, capacidad y que `ldh-assets-r1-pruebas` no existe antes de crear únicamente esa D1 aislada y vacía. La documentación oficial confirma que D1 Free rechaza el exceso en vez de facturarlo.
- Resultado esperado: una D1 de pruebas sin vincular a Workers ni aplicar esquema o datos en esta operación. Verificación: nombre, existencia y almacenamiento inicial en el inventario. Reversión: retirar solo la D1 de pruebas si se aprueba su eliminación y sigue vacía. Si aparece una actualización, suscripción o precio, detenerse. Después registrar el resultado antes de cualquier inicialización.

## 16/12/2026 06:30 UTC — VERIFICADO — D1 gratuita y aislada
- El panel confirmó los límites duros de la cuenta (2 de 10 bases antes del alta; lecturas, escrituras y almacenamiento por debajo del límite). Creada y verificada `ldh-assets-r1-pruebas`, ID `540af2fa-9135-4261-868a-872fdac856c6`, sin subir de plan ni cambiar R2. Sin enlaces a Workers, tablas o datos del proyecto todavía.

## 16/12/2026 06:30 UTC — EN CURSO — Esquema de pruebas con escrituras desactivadas
- Punto de retorno `ae7c1a8` y D1 `ldh-assets-r1-pruebas` recién creada. Antes de ejecutar, confirmar nombre e ID exactos y consultar que no haya tablas del proyecto. Solo se puede aplicar `almacenamiento-comun/schema.sql` en esta D1, con política inicial `max_bytes=0, uploads_enabled=0`, sin vincular servicios. Confirmar después tablas, triggers y política por consulta. Si el panel rechaza el esquema o se interrumpe, consultar inventario antes de reintentar. Reversión: conservar la base aislada sin vinculaciones; cualquier eliminación requiere confirmación. R2 permanece desactivado.

## 16/12/2026 06:32 UTC — VERIFICADO EN CLOUDFLARE — D1 inicializada sin cargos
- En la consola de `ldh-assets-r1-pruebas` sobre Workers Free, la comprobación previa no encontró objetos `ldh_asset_*`. El esquema canónico se aplicó en esa base aislada. Una consulta posterior confirmó 3 tablas, 2 triggers y 1 índice del proyecto, con `uploads_enabled=0`, `max_bytes=0`, 0 objetos y 0 referencias.
- R2 sigue sin activar. La tarifa publicada de R2 Standard factura los excesos y no se verificó un tope de coste cero, por lo que la fase remota de objetos y migración queda bloqueada bajo la instrucción del usuario. Mantener el núcleo en simulación para pruebas de R2. Cualquier alternativa para almacenamiento compartido real debe comprobar coste cero y retención antes de cambiar los requisitos aprobados. Sin vínculos a Workers ni operaciones en las bases existentes. No se contrató ningún servicio.
