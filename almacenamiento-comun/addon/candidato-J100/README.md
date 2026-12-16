# LDHconnect V32-J100 — candidato de desarrollo

**No es una versión publicada ni sustituye al J99 aprobado.** Conserva las operaciones actuales y añade únicamente una prueba local dentro de Despiece MM. El código de transporte y la página receptora están incorporados en este único PY. El resto de los archivos del addon instalado, en particular `planos.py`, se deben conservar.

## Ensayo controlado en Fusion
1. Guarda una copia del PY actualmente instalado (J99) y detén el complemento en Fusion. Para la prueba, sustituye solo `LDHconnectV2.py` por el candidato de este directorio. No cambies archivos de SIERRA, recursos, manifest ni `planos.py`.
2. Reinicia el addon. Abre un diseño de prueba, pequeño, preferiblemente guardado/sincronizado, con un PDF vinculado en Planos. Abre Despiece MM, revisa materiales y confirma la revisión.
3. Pulsa **Probar envío completo (local)** con **Incluir 3D en prueba local** activado. El navegador abre una página local de Configuración que lista materiales, cortes, planos por revisión y confirma recepción GLB tras verificar integridad. Comprueba los enlaces Abrir PDF y las revisiones.
4. Repite desmarcando Incluir 3D; los planos y materiales deben seguir presentes y el modelo indicar «No incluido». Repite con concepto compuesto y caso sin planos. Si falla, anota el mensaje y vuelve a J99. No subir estos diseños a una biblioteca remota.
5. Comprueba que las acciones habituales Enviar a Configuración (solo receta), JSON y ESKALA funcionan como antes. La prueba local no guarda conceptos ni cambios de asignaciones, no publica, no abre la biblioteca ESKALA ni visualiza aún el GLB. Permite una sesión local hasta 10 minutos y la transferencia de datos se cierra con el acuse. Una nueva prueba reemplaza la anterior.
6. Reversión: detener addon, restaurar la copia J99 (SHA-256 indicado en `build.py`), reiniciar.

La identidad de origen se toma de la revisión guardada de Fusion; preferir un diseño guardado y sin modificaciones pendientes. Los archivos recibidos tienen su SHA-256 independiente. El prototipo no hace persistencia ni comprueba el historial de revisiones de la nube.

## Reproducir
Desde este directorio, con la estructura del repositorio:
```sh
python3 build.py --base ../respaldo-J99/LDHconnectV2.py --transfer ../../transferencia
python3 -m py_compile LDHconnectV2.py
python3 test_candidate.py --base ../respaldo-J99/LDHconnectV2.py --transfer ../../transferencia
```

El generador verifica el hash J99 exacto. Pruebas aisladas: lógica integrada con API Fusion simulada, recursos servidos por HTTP, cancelación, cambio de documento, falta de PDF, modelo opcional, reemplazo de sesión, ausencia de acuse anticipado y comprobación AST de funciones J99 sin cambios excepto los cinco puntos de integración conocidos. Las pruebas reales en Fusion/Chrome/Edge y con PDF real siguen pendientes en el equipo de trabajo.

SHA-256 candidato: `f53ac886f67bd94fe7597eed0e255c1f100c34318e4983a3ff21b9987f2b0133`.
