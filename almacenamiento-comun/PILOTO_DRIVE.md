# Piloto privado de Google Drive

El piloto usa una carpeta privada en **Mi unidad** y datos ficticios. El adaptador solo admite un propietario en la carpeta y los archivos. LDH y ESKALA comparten el contenido por SHA-256 y guardan sus referencias por separado. El límite de 4 MiB por archivo corresponde a esta prueba con cargas multipartes. La prueba usa D1 local con Miniflare.

## Prueba local

Con Node 24, ejecuta `npm ci` y `npm test` desde `almacenamiento-comun`. Los casos usan un PDF y un GLB sintéticos. Verifican deduplicación, integridad, revocación de una referencia y traslado de los mismos bytes a R2 simulado conservando las referencias. La denegación por ámbito se simula en el banco de pruebas. Los permisos reales de LDH y ESKALA dependen de la futura integración con sus aplicaciones.

## Prueba con Drive real

Usa una carpeta dedicada, sin usuarios invitados ni acceso por enlace, y un token OAuth temporal de una aplicación de prueba autorizada para acceder a esa carpeta con la API de Drive. Configura `LDH_DRIVE_PILOT_FOLDER` y `LDH_DRIVE_PILOT_ACCESS_TOKEN` en el proceso local que ejecuta la prueba. Conserva el token fuera de Git y del chat. Mantén la misma aplicación OAuth para repetir el ensayo y reconocer las propiedades privadas de los archivos.

Ejecuta `node --test --test-name-pattern="live Drive" core.integration.test.mjs` desde `almacenamiento-comun`. Activa la ejecución real con `LDH_DRIVE_PILOT_RUN=1`. La prueba consulta primero la cuota disponible si Google la devuelve y deja en la carpeta los dos archivos ficticios. En otra ejecución se comprueban y reutilizan los mismos archivos.

## Traslado posterior a Cloudflare

La prueba local copia los bytes verificados a las claves SHA-256 de R2 y lee las referencias existentes a través del adaptador nuevo. Una migración real requiere inventario completo, verificación de los objetos, revisión de permisos y autorización antes de conmutar el almacenamiento. Los originales se conservan hasta que se complete la verificación.
