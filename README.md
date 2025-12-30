# Convertidor PDF → Word (DOCX)

Convierte PDFs a Word (.docx). Si el PDF ya tiene texto real, preserva el layout; si es escaneado, puede hacer OCR para volverlo editable.

## Lo esencial (rápido)

- **Ejecutar menú interactivo**: `python convertir_pdf_word.py`
- **Convertir un PDF**: `python convertir_pdf_word.py "ruta/al/archivo.pdf"`
- **Forzar OCR**: `python convertir_pdf_word.py --ocr "ruta/al/archivo_escaneado.pdf"`
- **Convertir carpeta completa**: `python convertir_pdf_word.py "RUTA/CARPETA"`
- **Versión con aislamiento (Docker)**: ver sección "Contenedor Docker".

## Instalación

Requiere **Python 3.10+**.

### Opción recomendada (con OCR y autodetección)

```bash
python -m pip install --upgrade pip
pip install pdf2docx PyMuPDF python-docx pillow pytesseract ocrmypdf
```

### Opción reproducible (versiones fijadas)

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Opción con verificación de hashes (supply-chain hardening)

Linux/macOS:

```bash
./scripts/lock_with_hashes.sh
pip install --require-hashes -r requirements-hashes.txt
```

Windows (PowerShell):

```powershell
./scripts/lock_with_hashes.ps1
pip install --require-hashes -r requirements-hashes.txt
```

### Opción mínima (solo PDFs con texto real, sin OCR)

```bash
python -m pip install --upgrade pip
pip install pdf2docx
```

### Dependencias del sistema para OCR

Necesitas Tesseract (y Ghostscript para la ruta OCR de alta fidelidad con ocrmypdf).

Windows:

```powershell
choco install tesseract -y
choco install ghostscript -y   # recomendado
```

Debian/Ubuntu:

```bash
sudo apt update
sudo apt install -y tesseract-ocr tesseract-ocr-spa ghostscript
sudo apt install -y python3-tk   # opcional para selector de archivos
```

Fedora:

```bash
sudo dnf install -y tesseract tesseract-langpack-spa ghostscript
sudo dnf install -y python3-tkinter   # opcional
```

Arch:

```bash
sudo pacman -S --needed tesseract tesseract-data-spa ghostscript
sudo pacman -S --needed tk   # opcional
```

Notas:
- `PyMuPDF` se usa para detectar si un PDF tiene texto (`modo=auto`). Sin él, el script asumirá texto y podría no activar OCR automáticamente.
- Tesseract idioma español suele venir con `spa.traineddata`; si falta, añade el paquete de idioma en la carpeta tessdata.

## Uso detallado (CLI)

- Auto (detecta texto, OCR si hace falta):
  ```bash
  python convertir_pdf_word.py "archivo.pdf"
  ```
- Forzar OCR:
  ```bash
  python convertir_pdf_word.py --ocr "archivo_escaneado.pdf"
  ```
- Forzar directo (sin OCR):
  ```bash
  python convertir_pdf_word.py --directo "archivo.pdf"
  ```
- Múltiples PDFs:
  ```bash
  python convertir_pdf_word.py "a.pdf" "b.pdf" "c.pdf"
  ```
- Múltiples PDFs con carpeta destino:
  ```bash
  python convertir_pdf_word.py "a.pdf" "b.pdf" "D:\salida"
  ```
- Carpeta completa:
  ```bash
  python convertir_pdf_word.py "D:\carpeta_con_pdfs"
  ```

Menú interactivo (Tkinter opcional para selector de archivos):

```bash
python convertir_pdf_word.py
```

## Seguridad práctica

- Uso previsto **local**, sin exponer en red.
- No ejecutar como admin/root salvo necesidad.
- Límite de tamaño por defecto: **200 MB** (ajustable con `MAX_PDF_MB`).
- Se rechazan PDFs que sean enlaces simbólicos.
- Mantén dependencias actualizadas o usa hash-checking (`--require-hashes`).
- Para PDFs sospechosos, usa el contenedor Docker o una VM desechable.
- Más detalles en [SECURITY.md](SECURITY.md).

## Contenedor Docker (aislamiento recomendado)

Construir imagen:

```bash
docker build -t convertir-pdf-word .
```

Ejecutar (monta la carpeta actual como /data):

```bash
docker run --rm -v "${PWD}:/data" convertir-pdf-word "./data/archivo.pdf"
```

Variables útiles dentro del contenedor:
- `MAX_PDF_MB`: límite de tamaño (MB).
- `TESSDATA_PREFIX`: ruta a tessdata si usas paquetes de idioma personalizados.

## Solución de problemas

- DOCX sin texto editable: probablemente era escaneado. Usa `--ocr` o menú opción 5.
- Tesseract no encontrado: verifica `tesseract --version` (PowerShell o bash).
- OCR de alta fidelidad falla: instala Ghostscript; el script caerá a OCR simple si no está.
- No aparece selector de archivos: en Linux instala `python3-tk`.

## Licencia

MIT. Ver [LICENSE](LICENSE).
