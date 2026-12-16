# LDHconnect V32-J103 — Configuración LDH real, prueba local

Candidato de desarrollo de almacenamiento común, no producción. Generado a
partir de J102 (hash fijado), con el HTML real de Configuración LDH
`modulos/configuracion.html` del commit LDH
`33eb5c7af56e3fd25819c65ee4dc83d4d1187c24`, a través del runner local
verificado, sin scripts de sincronización/Firebase/Stock remoto. Se embeben
seis recursos exactos comprimidos. El servidor sigue limitado a 127.0.0.1,
Host y origen exactos, nonce, TTL, tamaño/hash y CSP. No hay costes ni
publicación ni escritura de concepto/diseño. No conecta el módulo habitual.

**En Fusion:** sustituir únicamente LDHconnectV2.py del candidato anterior.
Abrir Despiece MM, confirmar vínculos existentes, incluir 3D si se desea,
pulsar Probar envío completo (local). Abre Configuración LDH de desarrollo,
con editor real, materiales y apartado Planos del concepto. Consultar PDF,
renombrar, ordenar, quitar/restaurar o añadir manual. El modelo GLB es opcional
y se conserva temporalmente, VER 3D aún desactivado. Guardado también
desactivado hasta la conexión al almacenamiento privado. El envío habitual
Enviar a LDH (solo receta) y herramientas aprobadas no cambian.

## Reproducción
```sh
python3 build.py --base ../candidato-J102/LDHconnectV2.py --ldh /ruta/ldh
python3 test_candidate.py --base ../candidato-J102/LDHconnectV2.py --ldh /ruta/ldh --transfer ../../transferencia
LDH_REPO=/ruta/ldh LDH_TRANSFER_DIR=/ruta/eskala/almacenamiento-comun/transferencia node --test test_candidate.mjs
```
4/4 pruebas nuevas, 12/12 del módulo LDH. Sintaxis Python comprobada y
generación determinista; AST solo cambia Review.__init__ y runtime local
(más constante VERSION). Pendiente comprobación visual en PC real, no se ha
ejecutado Fusion ni Chromium en el entorno. Revertir sustituyendo el PY
anterior J102/J101. Próximo paso: reutilizar visor ESKALA bajo demanda.

## Continuidad y seguridad
El PY completo no se vuelve a subir a GitHub: la revisión de seguridad
ha bloqueado esa duplicación por una clave de configuración heredada de J102.
Los seis recursos nuevos examinados no contienen dicha clave. Se sincronizan
el generador, fixture y pruebas, sin credenciales. Para reconstruir el
candidato byte a byte, obtener J102 del commit ESKALA registrado y LDH en
33eb5c7, ejecutar build.py y verificar SHA-256:
`4c19d037775594b9d6188b4c0b770872a79b20fa0e637c5ea693ea0a667ea5a7`
(677191 bytes). No publicar automáticamente el archivo reconstruido.
