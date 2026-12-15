# ESKALA Studio

Biblioteca y visor de diseños 3D para compartir por WhatsApp y correo.

[Aplicación publicada](https://romanfreebiker.github.io/fusion-vr-studio/)

Los enlaces más cortos usan is.gd y abren la tarjeta del diseño en ESKALA Studio. GitHub Pages conserva las rutas públicas anteriores y proporciona una dirección alternativa si el servicio de acortamiento no está disponible al generar una tarjeta.

## Planos de Fusion en Central y Terminal Taller

ESKALA Central recibe un diseño GLB y varios PDF generados por LDHconnect. **Guardar diseño** registra el paquete en Central. **Archivo → Planos** permite abrir, añadir, renombrar, sustituir y quitar PDF de la ficha. Las revisiones guardadas en Central se mantienen aparte de los planos publicados en taller.

**Taller → Enviar a Terminal** y **Dirección → Enviar a Dirección** muestran los PDF del diseño, todos desmarcados. Central envía el 3D y solo los planos que marques. Para un trabajo que ya está en el Terminal, **Actualizar planos en Terminal** confirma una nueva selección. El catálogo y el almacenamiento de los modelos 3D siguen el flujo existente de ESKALA. Los PDF se guardan en tablas privadas de la base D1 existente. Planos tiene un límite propio de 128 MiB para reservar espacio a la operación de ESKALA.

**Compartir con terceros** permite elegir los PDF para cada enlace, tanto al copiarlo como al preparar WhatsApp o correo. En Dirección solo se pueden reenviar los PDF que Central haya compartido con Dirección. Cada enlace conserva su selección y las revisiones publicadas hasta su caducidad o revocación. En el visor aparece **Planos** cuando el envío incluye PDF.

Utiliza el enlace D1 `DB` del Worker de permisos. Las tablas de planos se inicializan al primer uso autorizado. Prueba primero con un modelo de demostración. En Terminal, se comprueban tanto la publicación hecha por Central como el acceso y la presencia actuales del trabajo. Al renovar el enlace del Terminal, vuelve a enviar la selección de planos desde el navegador de Central que conserva el nuevo enlace.

El respaldo anterior a Planos es el commit `7f742caed850f8e32b968ebb52a995c23dc56276`; la copia Git independiente contiene esa revisión. La reversión de la función consiste en volver a servir esa revisión de la web y de su Worker, conservando las tablas de planos para poder recuperar los archivos. El respaldo anterior a la selección para Dirección y terceros está en `respaldo/antes-planos-direccion-terceros`.
