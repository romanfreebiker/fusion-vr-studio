# Paquete local Configuración — piloto R1

Código de desarrollo sin acceso remoto, sin despliegue y sin modificaciones del addon J99. El envío vigente hacia ESKALA con planos se mantiene intacto. Este piloto separa el transporte del almacenamiento definitivo.

## Contrato `ldh-config-assets-1`
- `source`: ID y revisión de diseño de Fusion, o `null` cuando no hay planos y el diseño aún no está guardado.
- `recipe`: descriptor del JSON actual `ldh_concepts_v2`; sus validadores de receta sencilla/variable/compuesta en Configuración siguen siendo obligatorios.
- `plans`: lista de ID de plano, nombre, revisión y orden, más descriptor del archivo. Dos planos con contenido idéntico conservan identidades independientes.
- `model`: nombre y descriptor del GLB, o `null`. En la futura opción de interfaz estará incluido por defecto, con posibilidad de desactivarlo. Se usará el exportador GLB J99 (pegatinas y texturas incluidas).
- Descriptor: SHA-256, tamaño en bytes y MIME. Los bytes se descargan una sola vez por hash y permanecen temporalmente en memoria. No meter bytes dentro de las recetas ni Firestore.

El servidor se liga exclusivamente a `127.0.0.1`, abre un puerto dinámico y valida Origin, Host, nonce y ruta. Solo admite un origen local de pruebas. Caduca como máximo a los 10 minutos; puede cerrarse antes. El receptor valida formato, tamaños, integridad SHA-256 y cabeceras PDF/GLB. La apertura/renderización completa de los documentos y las autorizaciones de la aplicación de destino siguen pendientes. No se debe cambiar el límite de origen hacia producción hasta integrar y probar el flujo de navegador y la confirmación de recepción.

Límites: receta 1 MB, 12 PDF, 12 MiB por PDF, 40 MiB acumulados de PDF lógicos, GLB 75 MiB, total de objetos distintos 100 MB. Estos límites protegen una sesión local; no son la cuota acumulada de almacenamiento remoto. Los bytes se mantienen en memoria, por lo que también hay que verificar consumo en PC real antes de generalizar.

## Pruebas reproducibles
Desde este directorio, con Python 3 y Node 24, sin dependencias externas:

```sh
python3 -m unittest -v draft_transfer_test.py
node --test draft-receiver.test.mjs
```

Fixture sintética; no se llama a Fusion, Firebase, ESKALA, GitHub Pages ni Cloudflare. El test en Node envía Origin explícitamente: no prueba permisos de acceso a loopback de Chrome/Edge ni CORS en navegadores reales. Los PDF sintéticos prueban integridad y encabezado, no su representación.

## Siguiente fase
1. Recuperar/confirmar `planos.py` instalado. En una copia J99, añadir selección `Incluir 3D` activada y preparar los PDF existentes mediante `linked_plan_files` y `check_plan_files`. Reutilizar `eskala_export_glb` y validar identidad/revisión del documento. Mantener el JSON alternativo vigente para materiales y no simular que incluye archivos.
2. Conectar un receptor de Configuración de pruebas a este contrato, conservar validación de recetas y mostrar el borrador sin escribir datos de producción. Confirmación al addon solo tras recibir y verificar todos los bytes. Comprobar navegación entre borrador y edición existente.
3. Implementar persistencia de referencias mediante el núcleo común con almacenamiento aislado, permisos, límites verificables y visor bajo demanda. No publicar los GLB ni PDFs como condición para vincularlos a LDH. Validar deduplicación entre destinos, no solo en un paquete local.

## Receptor piloto local
`pilot_server.py` sirve la página estática desde un segundo puerto de loopback y una ruta aleatoria. Sin CDN ni acceso a producción. `recipe-validation.mjs` extrae el validador real del editor de Configuración de la rama LDH (commit 7147c135119db34fbc3c38e2f12d30ff32fbfe40), sin ejecutar sus mutaciones del editor. Revisa recetas simples y compuestas, líneas/unidades, cortes y geometría. La página muestra materiales, enlaces temporales PDF (un blob por hash) y constancia de recepción del GLB, no un renderizador 3D. No verifica que los vínculos de Stock existan en la base real. Tras validar el paquete y mostrarlo, el navegador envía un POST vacío a la ruta de acuse; el servidor corta la transferencia, libera sus bytes y mantiene la página local durante un máximo de diez minutos. La recepción no implica guardado. Cualquier fallo deja el paquete sin acuse y caduca automáticamente.

Pruebas ampliadas (incluye las anteriores):
```sh
python3 -m unittest -v draft_transfer_test.py pilot_test.py
node --test draft-receiver.test.mjs pilot.test.mjs
```
El piloto se puede comprobar en Fusion con una copia J100, una vez incorporado el botón de prueba. Aún requiere ensayo en navegador real, con y sin planes y 3D, y con un concepto compuesto. No se debe cambiar el flujo habitual de envío para una prueba.
