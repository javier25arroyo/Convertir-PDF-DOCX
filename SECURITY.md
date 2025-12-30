# Política de seguridad

Este proyecto es un script local de conversión de PDF a Word. No expone servicios en red ni envía archivos a servidores externos: todo el procesamiento ocurre en tu propio equipo.

Aun así, es importante seguir algunas buenas prácticas para reducir riesgos de seguridad al usarlo.

## Alcance

- Este script está pensado para uso **local** por parte de una sola persona.
- No está diseñado como servicio web ni API pública.
- Si decides integrarlo en una aplicación mayor (por ejemplo, un servidor web), eres responsable de añadir controles de seguridad adicionales (sandboxing, límites de tamaño, validación de entrada, etc.).

## Buenas prácticas recomendadas

- **No ejecutes el script con privilegios de administrador** (ni como `root` en Linux) salvo que sea estrictamente necesario.
- **No abras PDFs de origen dudoso** en un entorno de producción o con datos sensibles. Los PDFs pueden contener contenido malicioso dirigido a los visores de PDF.
- Mantén **Python y las dependencias actualizadas** (`pip install --upgrade ...`) para recibir parches de seguridad de terceros.
- Usa un **entorno virtual** dedicado para este proyecto (`venv`/`.venv`) para aislar dependencias.
- Si integras este script en otra aplicación, aplica **controles de tamaño** al PDF (por ejemplo, límite de MB) para evitar consumos excesivos de memoria/CPU con archivos gigantes.
- Considera procesar documentos especialmente sensibles en un entorno aislado (por ejemplo, máquina virtual) si tu modelo de amenaza lo requiere.
- **Límite de tamaño configurado**: por defecto 200 MB. Puedes modificarlo con la variable de entorno `MAX_PDF_MB` (ej. `MAX_PDF_MB=50`).
- **Sin enlaces simbólicos**: el script rechaza PDFs que sean symlinks.
- **Verificación de hashes**: puedes generar `requirements-hashes.txt` con los scripts en `scripts/` y luego instalar con `pip install --require-hashes -r requirements-hashes.txt` para evitar que se descarguen ruedas manipuladas.
- **Aislamiento recomendado**: para PDFs de origen dudoso, considera usar el contenedor Docker incluido (ver README) o una VM desechable.

## Entrada de usuario

- El script asume que los parámetros proporcionados por línea de comandos son **rutas de archivos** o carpetas.
- No ejecuta comandos del sistema a partir de la entrada del usuario (no usa `shell=True` ni construye comandos desde la línea de comandos del usuario).
- Si reutilizas el código en otro contexto (por ejemplo, una API que recibe rutas por HTTP), valida siempre la entrada y evita pasarla directamente a procesos externos.

## Reporte de problemas de seguridad

Si detectas un posible problema de seguridad relacionado con este proyecto:

- Describe el problema de la forma más clara posible.
- Incluye pasos para reproducirlo y versión de Python/SO.
- Usa el canal que utilices para este proyecto (por ejemplo, issues en un repositorio Git).

## Descargo de responsabilidad

Este proyecto se distribuye **sin garantías de ningún tipo**, según la licencia MIT incluida en `LICENSE`. El autor no se hace responsable de daños directos o indirectos derivados del uso del software.
