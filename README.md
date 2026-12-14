# ESKALA Studio

Biblioteca y visor de diseños 3D para compartir por WhatsApp y correo.

[Aplicación publicada](https://romanfreebiker.github.io/fusion-vr-studio/)

Los enlaces más cortos usan is.gd y abren la tarjeta del diseño en ESKALA Studio. GitHub Pages conserva las rutas públicas anteriores y proporciona una dirección alternativa si el servicio de acortamiento no está disponible al generar una tarjeta.

## Planos de Fusion en Central y Terminal Taller

La rama `feature/planos-fusion` añade la recepción conjunta de un diseño GLB y varios PDF generados por LDHconnect. **Guardar diseño** registra el paquete en Central. En la ficha, **Archivo → Planos** permite revisar los PDF, elegir los que necesita taller y publicar la selección. Los PDF se almacenan en el bucket privado `eskala-planos-privados`. El modelo 3D usa el mismo catálogo y almacenamiento de ESKALA que los diseños existentes.

Para una prueba de integración, prepara un bucket R2 privado y enlázalo al Worker de permisos como `PLANOS`. Sirve Central y Terminal con el código de la rama y el origen admitido por sus servicios. Conserva el bucket privado y prueba primero con un modelo sin datos de producción. En Terminal, se comprueban tanto la publicación hecha por Central como el acceso y la presencia actuales del trabajo. Al renovar el enlace del Terminal, vuelve a enviar la selección de planos desde el navegador de Central que conserva el nuevo enlace.

El respaldo anterior a Planos es el commit `7f742caed850f8e32b968ebb52a995c23dc56276`; la copia Git independiente contiene esa revisión. La reversión de la función consiste en volver a servir esa revisión de la web y de su Worker, conservando el bucket para poder recuperar los archivos. La rama de prueba no cambia la publicación en producción.
