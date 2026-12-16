# LDH / ESKALA — Almacenamiento común R1
Fecha: 16/12/2026. Requisitos acordados con el usuario. Referencia del addon: LDHconnect V32-J99 (aprobado; J97 se conserva como respaldo histórico).
Estado: desarrollo aislado; no desplegado ni autorizado para producción.

## Objetivo y requisitos no negociables
- GitHub queda para el código; PDF, GLB, miniaturas y texturas de los modelos irán a R2 privado (clase Standard). Firestore guarda solo datos de negocio y referencias; nunca bytes de archivos.
- Un solo objeto por contenido SHA-256, incluso cuando se vincula desde varios conceptos o diseños. Identidad de plano, nombre, revisión y orden independientes del objeto físico.
- LDHconnect conserva la herramienta actual de vinculación de planos en Fusion. Enviar a ESKALA entrega GLB con texturas/pegatinas y planos. Enviar a Configuración entrega materiales, despiece, cortes, geometría de optimización y planos, con GLB opcional activado por defecto. Nada modifica las herramientas aprobadas SIERRA, NESTRA, Despiece y PEGATINAS.
- Si se envía primero a ESKALA y luego a Configuración (o a la inversa), reutilizar los objetos existentes. No obligar a publicar un diseño en la biblioteca de ESKALA para vincular su 3D a un concepto de LDH.
- Configuración reutiliza el apartado actual Planos del concepto; recibe PDF de Fusion y carga manual desde PC, permite renombrar, ordenar, consultar/imprimir, revisar, quitar y restaurar. Botón VER 3D con visor ESKALA reutilizado; cargar únicamente cuando se abre. Mantener pegatinas/texturas.
- Cálculo conserva consulta de planos; incorporar consulta de planos y 3D en Agenda, Fabricación y terminales pertinentes, también para conceptos compuestos y variables; distinguir la partida y su revisión. No cambiar una revisión de fabricación en curso silenciosamente.
- Conservar permisos de Central, Dirección, operarios y terceros. Toda lectura se autoriza por vinculación y alcance (no por conocer un hash). No exponer un bucket público ni credenciales en HTML/JavaScript o Fusion. Revocar acceso al eliminar la vinculación autorizada; no eliminar físicamente si otra vinculación, revisión protegida o papelera sigue usando el objeto.
- Migrar desde Drive a R2 por lotes, sin descarga manual: preservar nombre, concepto, orden, identidad y originales, detectar duplicados, comprobar hash/tamaño y apertura, registrar fallos y reintentar. No borrar Drive ni retirar sus campos hasta verificar todas las migraciones. Después retirar la dependencia de Drive para planos. Migrar también PDFs D1 de ESKALA y GLBs/miniaturas GitHub con verificación y posibilidad de reversión. No reescribir historial Git.
- Papelera y eliminación controlada de huérfanos; plazo de retención por acordar. La limpieza física permanece desactivada hasta verificar referencias cruzadas y aprobar política; no eliminar revisiones activas.
- Capacidad de referencia R2 Standard: 10 GB-mes gratuitos de cuenta, 1 millón operaciones clase A, 10 millones B. No activar servicios de pago sin autorización. Aviso 7 GB; aviso reforzado 8,5 GB; bloqueo preventivo a 9 GB (bytes decimales) o antes según uso de otros buckets y operaciones. Mantener siempre las lecturas y funciones de negocio dentro de sus límites; no garantizar gratuidad global basándose solo en el tamaño del bucket.
- Actualización automática al abrir módulos (norma R34/R35). Sin recargas durante ediciones, sin borrar datos ni sesiones. Android, iPhone, PC. Sin intervención manual rutinaria.

## Secuencia de implantación
1. Respaldos: ramas respaldo-20261216-antes-almacenamiento-comun en LDH, ESKALA, NEXO; J97 intacto y J99 respaldado byte por byte en `almacenamiento-comun/addon/respaldo-J99/`. Ramas de desarrollo independientes. Antes de migrar datos reales, exportar referencias y metadatos de Firestore/D1, inventario de R2 y catálogo y comprobar restauración.
2. Núcleo de almacenamiento privado por hash y control de cuota con reserva atómica D1. R1 no tiene endpoints públicos, migración, borrado automático ni cambios de interfaces. Es una primera pieza verificable, no un servicio operativo.
3. Activar R2 privado Standard y base de metadatos de pruebas, comprobar consumo y coste de cuenta, autenticar acceso de LDH/ESKALA con reglas de servidor y pruebas de permisos. Pruebas de fallo, concurrencia, integridad, cuotas, restauración.
4. Integrar ESKALA y LDH (doble lectura transitoria, referencias estables); migrar con copia previa y reconciliación. 
5. Adaptar una copia de J99 al envío de Configuración: paquete de materiales + planos + GLB opcional; conservar el transporte local autenticado y evitar introducir secretos.
6. Visor y planes en conceptos/OT y terminales. Pruebas reales PC y móvil, revisión de rendimiento y permisos.
7. Tras aprobación y validación de referencias, retirar dependencia de Drive y activar limpieza controlada. Mantener reversión hasta validar.

## Bloqueos actuales
No hay acceso de administración Cloudflare ni verificación de facturación a través del conector de esta sesión. El código de la rama no se publica en producción. No se ha tocado D1/Firestore/R2 ni datos reales. El uso total y las cuotas de cuenta deben verificarse antes de activar escrituras. No crear un bucket público.

## Cambio de secuencia aprobado — 16/12/2026
- Se prioriza la integración funcional de addon J99 (copia de desarrollo), Configuración LDH, ESKALA y visor, antes de resolver OAuth Drive o activar R2. Se mantienen todos los requisitos funcionales y de seguridad anteriores.
- Pruebas locales con datos ficticios primero; almacenamiento existente de ESKALA como opción transitoria aislada, solo tras verificar capacidad y autorización de publicación (repositorios públicos). Máximo cinco diseños y 100 MB adicionales acumulados, incluyendo revisiones y auxiliares; detener cargas si no puede verificarse el límite. No subir datos reales ni binarios a Firestore. No cambiar producción.
- Identificadores y referencias independientes del proveedor, deduplicación SHA-256 y migración verificada a R2 privado obligatoria antes de generalizar el uso. Mantener planos originales de Drive y no activar gastos. La conexión de ChatGPT con Drive no es requisito para desarrollar la integración.
- Orden inmediato: inspeccionar ramas y addon estable, adaptar envíos diferenciados, recepción de planos y GLB opcional en Configuración, visor bajo demanda, consulta en OT y terminales. Probar cada paso y registrar continuidad antes y después. Los pasos de almacenamiento remoto quedan pendientes de capacidad y autorización verificadas.

## Base del addon aprobada — 16/12/2026
- V32-J99 sustituye a J97 como base para las siguientes implementaciones. Conservar pegatinas multilínea, tipos etiqueta/instrucción/aviso con amarillo/azul/rojo y crecimiento de altura sin reducir tamaño de letra. No alterar las herramientas aprobadas. Respaldo exacto del PY en `almacenamiento-comun/addon/respaldo-J99/LDHconnectV2.py`, commit `5ffe6dda47370467cffcd614ed23c4167ebd26e5`. Prueba de Fusion confirmada por el usuario; exportación ESKALA J99 pendiente de verificar.
