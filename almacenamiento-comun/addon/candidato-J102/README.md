# LDHconnect V32-J102 — Configuración integrada de desarrollo

Candidato sobre J101 exacto. Los cinco recursos se incorporan comprimidos y verificados a partir del commit LDH `7f3aa5bb61bf16f75044909019f294e8eb6f70bd` (modulos/configuracion-fusion-piloto/generated). El único cambio funcional es la página receptora local: copia aislada de Configuración, con sus tablas y loader real, más gestor temporal de planos. Ningún acceso a Firebase, Stock real ni almacenamiento remoto. No se toca el editor de producción. J101, J99 y los otros archivos del addon permanecen.

## Ensayo en Fusion
1. Guarda copia del PY actualmente instalado, detén addon, sustituye solo LDHconnectV2.py y reinicia. Conserva planos.py y resto del addon.
2. En un diseño ficticio guardado con planos vinculados, abre Despiece MM, confirma su revisión y pulsa **Probar envío completo (local)**. Aparece Configuración de desarrollo con los materiales en sus tablas y los PDF bajo Planos del concepto. Comprueba Abrir PDF, renombrar, ordenar, quitar y restaurar desde papelera. Puedes incorporar un PDF manual de prueba.
3. Repite con Incluir 3D activado/desactivado. El GLB se verifica y se retiene en memoria, pero VER 3D y Guardar Concepto están desactivados de momento. Las operaciones de planos son solo temporales; al cerrar la página se liberan los archivos. No se modifica la ficha real ni se publica diseño.
4. Si hay un error, restaura J101. El botón Enviar a LDH (solo receta) y ESKALA vigente no cambian.

## Reproducción
Desde este directorio, con la rama LDH recuperada y las rutas absolutas correctas:
```sh
python3 build.py --base ../candidato-J101/LDHconnectV2.py --resources /ruta/ldh/modulos/configuracion-fusion-piloto/generated
python3 -m py_compile LDHconnectV2.py
python3 test_candidate.py --base ../candidato-J101/LDHconnectV2.py --resources /ruta/ldh/modulos/configuracion-fusion-piloto/generated --transfer ../../transferencia
LDH_CONFIG_PILOT=/ruta/ldh/modulos/configuracion-fusion-piloto/generated LDH_TRANSFER_DIR=/ruta/eskala/almacenamiento-comun/transferencia node --test test_candidate.mjs
```
El servidor conserva script-src self, conexiones solo loopback, y permite CSS inline porque el editor real lo usa (no scripts inline). Las pruebas usan datos ficticios y DOM simulado; falta ensayo visual y en Fusion real.
SHA-256: `c66c1cefb51beb43ad1cd8af1f6083a4cb81508f19ad4cfd60ff5cab6ec7f9b5`.
