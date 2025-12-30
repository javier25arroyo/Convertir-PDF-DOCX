"""
Programa para convertir archivos PDF a Word (.docx)
Autor: Generado con GitHub Copilot
Fecha: Diciembre 2025
"""

import os
import sys
import shutil
from pathlib import Path
from pdf2docx import Converter


def _leer_entorno_float(nombre: str, predeterminado: float) -> float:
    """Lee una variable de entorno como float; si falla, devuelve el valor por defecto."""
    try:
        val = os.environ.get(nombre)
        if val is None:
            return predeterminado
        return float(val)
    except Exception:
        return predeterminado


def verificar_pdf_seguro(ruta_pdf_path: Path) -> None:
    """Valida requisitos básicos del PDF para mitigar abusos y consumo excesivo.

    - Rechaza rutas que sean enlaces simbólicos.
    - Limita tamaño máximo (configurable con MAX_PDF_MB, por defecto 200 MB).
    """

    if ruta_pdf_path.is_symlink():
        raise ValueError("No se permiten enlaces simbólicos para el PDF de entrada.")

    max_mb = _leer_entorno_float("MAX_PDF_MB", 200.0)
    try:
        size_bytes = ruta_pdf_path.stat().st_size
    except Exception as e:
        raise FileNotFoundError(f"No se pudo acceder al archivo '{ruta_pdf_path}': {e}") from e

    size_mb = size_bytes / (1024 * 1024)
    if size_mb > max_mb:
        raise ValueError(
            f"El archivo es demasiado grande ({size_mb:.1f} MB). "
            f"Límite actual: {max_mb:.0f} MB (ajustable con MAX_PDF_MB)."
        )


def configurar_tesseract_si_disponible() -> str | None:
    """Intenta localizar y configurar Tesseract para OCR y su tessdata.

    - Usa variables de entorno TESSERACT_EXE/TESSERACT_CMD si existen.
    - Busca en PATH y rutas comunes de Windows.
    - Si se encuentra, agrega su carpeta al PATH y configura TESSDATA_PREFIX.
    """

    candidatos: list[str] = []
    for env_name in ("TESSERACT_EXE", "TESSERACT_CMD"):
        val = os.environ.get(env_name)
        if val:
            candidatos.append(val)

    which = shutil.which("tesseract")
    if which:
        candidatos.append(which)

    candidatos.extend(
        [
            r"C:\Program Files\Tesseract-OCR\tesseract.exe",
            r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
        ]
    )

    for exe in candidatos:
        try:
            exe_path = Path(exe)
            if exe_path.exists() and exe_path.is_file():
                exe_dir = exe_path.parent
                exe_str = str(exe_path)
                # Configura pytesseract si está importado
                try:
                    import pytesseract
                    pytesseract.pytesseract.tesseract_cmd = exe_str
                except Exception:
                    pass
                # Asegura visibilidad y TESSDATA_PREFIX
                os.environ["PATH"] = str(exe_dir) + os.pathsep + os.environ.get("PATH", "")
                tessdata_dir = exe_dir / "tessdata"
                if tessdata_dir.exists():
                    os.environ["TESSDATA_PREFIX"] = str(tessdata_dir)
                return exe_str
        except Exception:
            continue

    # Fallback: si hay TESSDATA_PREFIX sin ejecutable, mantenerlo
    return None


def pdf_tiene_texto(ruta_pdf: Path, paginas_muestra: int = 2, minimo_chars: int = 30) -> bool:
    """Heurística simple: determina si el PDF contiene texto seleccionable.

    Esto es clave para que el Word sea realmente editable. Si el PDF es escaneado
    (solo imágenes), no hay texto que convertir y se requiere OCR.
    """
    try:
        import fitz  # PyMuPDF
    except Exception:
        return True

    try:
        doc = fitz.open(str(ruta_pdf))
        paginas = min(len(doc), max(1, paginas_muestra))
        total = 0
        for i in range(paginas):
            texto = doc[i].get_text("text")
            if not isinstance(texto, str):
                texto = ""
            total += len(texto.strip())
            if total >= minimo_chars:
                return True
        return False
    except Exception:
        # Si falla el análisis, no bloqueamos: intentamos conversión normal.
        return True


def convertir_pdf_a_word_ocr(ruta_pdf: str, ruta_salida: str | None = None, idioma: str = "spa") -> str:
    """Convierte un PDF escaneado a DOCX usando OCR.

    Estrategia (más similar a Adobe):
    1) OCR al PDF para crear una capa de texto (OCRmyPDF)
    2) Convertir ese PDF "buscable" a DOCX (pdf2docx)

    Si OCRmyPDF no está disponible o falla por dependencias del sistema, se usa
    un fallback más simple: OCR directo a texto y crear un DOCX con párrafos.

    Requisitos:
    - Paquetes: pillow, pytesseract (pip)
    - Binario externo: Tesseract-OCR instalado en el sistema y en PATH
      (o configurado vía pytesseract.pytesseract.tesseract_cmd).
    """
    ruta_pdf_path = Path(ruta_pdf)
    if not ruta_pdf_path.exists():
        raise FileNotFoundError(f"El archivo '{ruta_pdf_path}' no existe.")
    if ruta_pdf_path.suffix.lower() != '.pdf':
        raise ValueError(f"El archivo '{ruta_pdf_path}' no es un PDF.")

    if ruta_salida is None:
        ruta_salida_path = ruta_pdf_path.with_suffix('.docx')
    else:
        ruta_salida_path = Path(ruta_salida)
        if ruta_salida_path.suffix.lower() != '.docx':
            ruta_salida_path = ruta_salida_path.with_suffix('.docx')
    ruta_salida_path.parent.mkdir(parents=True, exist_ok=True)

    # Configura Tesseract si está instalado pero no está en PATH.
    configurar_tesseract_si_disponible()

    # Intento 1: OCRmyPDF (mejor preservación de diseño) + pdf2docx
    try:
        import tempfile
        import ocrmypdf

        tmp = tempfile.NamedTemporaryFile(prefix="ocr_", suffix=".pdf", delete=False)
        tmp_pdf = Path(tmp.name)
        tmp.close()

        print(f"📄 OCR (mejor calidad): {ruta_pdf_path.name}")
        print(f"   Origen: {ruta_pdf_path}")
        print(f"   Intermedio (PDF con texto): {tmp_pdf}")
        print(f"   Destino: {ruta_salida_path}")

        # Crea un PDF con capa de texto. Requiere binarios del sistema (Tesseract, Ghostscript).
        ocrmypdf.ocr(
            str(ruta_pdf_path),
            str(tmp_pdf),
            language=[idioma],
            deskew=True,
            rotate_pages=True,
            force_ocr=True,
            optimize=0,
            progress_bar=False,
        )

        # Ahora convertir el PDF OCR a DOCX con preservación de layout.
        cv = None
        try:
            cv = Converter(str(tmp_pdf))
            cv.convert(str(ruta_salida_path))
            print("✅ OCR + conversión a DOCX completados.")
            return str(ruta_salida_path)
        finally:
            try:
                if cv is not None:
                    cv.close()
            except Exception:
                pass
            try:
                if tmp_pdf.exists():
                    tmp_pdf.unlink()
            except Exception:
                pass
    except Exception as e:
        print("⚠️ OCR de alta fidelidad no disponible; usando OCR simple (texto).")
        print(f"   Detalle: {e}")

    # Intento 2 (fallback): OCR simple a DOCX (100% editable, pero menos parecido a Adobe)
    try:
        import fitz  # PyMuPDF
        import pytesseract
        from PIL import Image
        from docx import Document
    except Exception as e:
        raise RuntimeError(
            "Faltan dependencias para OCR. Instala 'pillow' y 'pytesseract' (pip) "
            "y asegúrate de tener 'python-docx' y 'PyMuPDF'."
        ) from e

    # Verificar si Tesseract está disponible
    try:
        _ = pytesseract.get_tesseract_version()
    except Exception as e:
        raise RuntimeError(
            "No se encontró Tesseract-OCR en el sistema. Instálalo y reintenta."\
        ) from e

    # Verificar idioma disponible; si no, usar 'eng'
    idioma_uso = idioma
    try:
        # Intentar cargar el idioma solicitado con un dummy
        pytesseract.image_to_string(Image.new("RGB", (1, 1), (255, 255, 255)), lang=idioma)
    except Exception:
        # Intentar configurar TESSDATA_PREFIX a rutas comunes
        for base in [
            Path(r"C:\Program Files\Tesseract-OCR"),
            Path(r"C:\Program Files (x86)\Tesseract-OCR"),
        ]:
            td = base / "tessdata"
            if td.exists():
                os.environ["TESSDATA_PREFIX"] = str(td)
                break
        # Reintentar con el idioma; si falla, fallback a inglés
        try:
            pytesseract.image_to_string(Image.new("RGB", (1, 1), (255, 255, 255)), lang=idioma)
        except Exception:
            idioma_uso = "eng"
            print("⚠️ Paquete de idioma no disponible; usando 'eng'.")

    print(f"📄 OCR (simple): {ruta_pdf_path.name}")
    print(f"   Origen: {ruta_pdf_path}")
    print(f"   Destino: {ruta_salida_path}")

    docx = Document()
    pdf = fitz.open(str(ruta_pdf_path))
    try:
        total_paginas = len(pdf)
        for i in range(total_paginas):
            page = pdf[i]
            mat = fitz.Matrix(2, 2)
            pix = page.get_pixmap(matrix=mat, alpha=False)
            img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)

            texto = pytesseract.image_to_string(img, lang=idioma_uso)
            for linea in (texto or "").splitlines():
                linea = linea.rstrip()
                if linea:
                    docx.add_paragraph(linea)
            if i < total_paginas - 1:
                docx.add_page_break()

        docx.save(str(ruta_salida_path))
        print("✅ OCR simple completado; DOCX generado.")
        return str(ruta_salida_path)
    finally:
        try:
            pdf.close()
        except Exception:
            pass


def seleccionar_archivo_pdf() -> str | None:
    """Abre un selector de archivos para elegir un PDF.

    Returns:
        Ruta del PDF seleccionado, o None si el usuario cancela.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    ruta = filedialog.askopenfilename(
        title="Selecciona un archivo PDF",
        filetypes=[("PDF", "*.pdf"), ("Todos los archivos", "*")],
    )
    root.destroy()
    return ruta or None


def seleccionar_guardado_docx(ruta_sugerida: Path) -> str | None:
    """Abre un selector para elegir dónde guardar el DOCX.

    Args:
        ruta_sugerida: Ruta sugerida del archivo de salida.

    Returns:
        Ruta del DOCX, o None si el usuario cancela.
    """
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    ruta = filedialog.asksaveasfilename(
        title="Guardar Word como…",
        defaultextension=".docx",
        initialfile=ruta_sugerida.name,
        initialdir=str(ruta_sugerida.parent),
        filetypes=[("Word", "*.docx")],
    )
    root.destroy()
    return ruta or None


def convertir_pdf_a_word(ruta_pdf: str, ruta_salida: str | None = None, modo: str = "auto") -> str:
    """
    Convierte un archivo PDF a formato Word (.docx)
    
    Args:
        ruta_pdf: Ruta del archivo PDF a convertir
        ruta_salida: Ruta opcional para el archivo Word de salida.
                    Si no se especifica, se crea en la misma ubicación del PDF.
    
    Returns:
        Ruta del archivo Word generado
    
    Raises:
        FileNotFoundError: Si el archivo PDF no existe
        ValueError: Si el archivo no es un PDF
    """
    # Validar que el archivo existe
    ruta_pdf_path = Path(ruta_pdf)
    if not ruta_pdf_path.exists():
        raise FileNotFoundError(f"El archivo '{ruta_pdf_path}' no existe.")
    
    # Validar que es un archivo PDF
    if ruta_pdf_path.suffix.lower() != '.pdf':
        raise ValueError(f"El archivo '{ruta_pdf_path}' no es un PDF.")

    # Mitigaciones básicas de seguridad y consumo de recursos
    verificar_pdf_seguro(ruta_pdf_path)
    
    # Definir ruta de salida si no se especificó
    if ruta_salida is None:
        ruta_salida_path = ruta_pdf_path.with_suffix('.docx')
    else:
        ruta_salida_path = Path(ruta_salida)
        # Asegurar que tenga extensión .docx
        if ruta_salida_path.suffix.lower() != '.docx':
            ruta_salida_path = ruta_salida_path.with_suffix('.docx')
    
    # Crear directorio de salida si no existe
    ruta_salida_path.parent.mkdir(parents=True, exist_ok=True)
    
    print(f"📄 Convirtiendo: {ruta_pdf_path.name}")
    print(f"   Origen: {ruta_pdf_path}")
    print(f"   Destino: {ruta_salida_path}")
    
    # Modo auto: si no hay texto, intentamos OCR para que quede editable.
    if modo not in {"auto", "directo", "ocr"}:
        raise ValueError("modo debe ser: 'auto', 'directo' u 'ocr'")

    if modo in {"auto", "ocr"}:
        if modo == "ocr" or not pdf_tiene_texto(ruta_pdf_path):
            return convertir_pdf_a_word_ocr(str(ruta_pdf_path), str(ruta_salida_path))

    # Realizar la conversión (PDF con texto real)
    cv = None
    try:
        cv = Converter(str(ruta_pdf_path))
        cv.convert(str(ruta_salida_path))
        cv.close()
        print(f"✅ Conversión completada exitosamente!")
        return str(ruta_salida_path)
    except Exception as e:
        print(f"❌ Error durante la conversión: {e}")
        raise
    finally:
        try:
            if cv is not None:
                cv.close()
        except Exception:
            pass


def convertir_multiples_pdfs(rutas_pdf: list[str] | list[Path], carpeta_salida: str | None = None) -> list[str]:
    """
    Convierte múltiples archivos PDF a Word
    
    Args:
        rutas_pdf: Lista de rutas de archivos PDF
        carpeta_salida: Carpeta opcional donde guardar los archivos convertidos
    
    Returns:
        Lista de rutas de los archivos Word generados
    """
    archivos_convertidos = []
    errores = []
    
    print(f"\n🔄 Iniciando conversión de {len(rutas_pdf)} archivo(s)...\n")
    print("-" * 50)
    
    for i, ruta_pdf in enumerate(rutas_pdf, 1):
        print(f"\n[{i}/{len(rutas_pdf)}]")
        try:
            if carpeta_salida:
                nombre_archivo = Path(ruta_pdf).stem + '.docx'
                ruta_salida = Path(carpeta_salida) / nombre_archivo
            else:
                ruta_salida = None
            
            archivo_word = convertir_pdf_a_word(str(ruta_pdf), str(ruta_salida) if ruta_salida else None)
            archivos_convertidos.append(archivo_word)
        except Exception as e:
            errores.append((ruta_pdf, str(e)))
            print(f"❌ Error: {e}")
    
    # Resumen final
    print("\n" + "=" * 50)
    print("📊 RESUMEN DE CONVERSIÓN")
    print("=" * 50)
    print(f"✅ Convertidos exitosamente: {len(archivos_convertidos)}")
    print(f"❌ Errores: {len(errores)}")
    
    if errores:
        print("\nArchivos con errores:")
        for archivo, error in errores:
            print(f"   - {archivo}: {error}")
    
    return archivos_convertidos


def convertir_carpeta(carpeta_origen: str, carpeta_destino: str | None = None) -> list[str]:
    """
    Convierte todos los archivos PDF de una carpeta
    
    Args:
        carpeta_origen: Carpeta que contiene los PDFs
        carpeta_destino: Carpeta opcional donde guardar los archivos Word
    
    Returns:
        Lista de rutas de los archivos Word generados
    """
    carpeta_origen_path = Path(carpeta_origen)
    
    if not carpeta_origen_path.exists():
        raise FileNotFoundError(f"La carpeta '{carpeta_origen_path}' no existe.")
    
    # Buscar todos los PDFs en la carpeta
    archivos_pdf = list(carpeta_origen_path.glob('*.pdf'))
    
    if not archivos_pdf:
        print(f"⚠️ No se encontraron archivos PDF en '{carpeta_origen_path}'")
        return []
    
    print(f"📁 Encontrados {len(archivos_pdf)} archivo(s) PDF en '{carpeta_origen_path}'")
    
    return convertir_multiples_pdfs(archivos_pdf, carpeta_destino)


def menu_interactivo():
    """Muestra un menú interactivo para el usuario"""
    print("\n" + "=" * 50)
    print("   🔄 CONVERTIDOR DE PDF A WORD")
    print("=" * 50)
    print("\nOpciones:")
    print("  0. Seleccionar PDF con explorador")
    print("  1. Convertir un archivo PDF")
    print("  5. Convertir PDF escaneado (OCR)")
    print("  2. Convertir múltiples archivos PDF")
    print("  3. Convertir todos los PDFs de una carpeta")
    print("  4. Salir")
    print("-" * 50)
    
    while True:
        try:
            opcion_raw = input("\nSelecciona una opción (0-5): ").strip()
        except KeyboardInterrupt:
            print("\n\n👋 ¡Hasta luego!")
            return
        opcion = opcion_raw
        # Soporta entradas como "0. ..." o "1 - ..."
        if opcion_raw:
            primer = opcion_raw.strip()[0]
            if primer.isdigit():
                opcion = primer

        if opcion == '0':
            ruta = seleccionar_archivo_pdf()
            if not ruta:
                print("⚠️ No se seleccionó ningún archivo (o no está disponible Tkinter).")
                continue

            ruta_pdf = Path(ruta)
            sugerida = ruta_pdf.with_suffix('.docx')
            ruta_guardado = seleccionar_guardado_docx(sugerida)
            if ruta_guardado is None:
                # Si se cancela el guardado, usamos la ruta sugerida.
                ruta_guardado = str(sugerida)

            try:
                convertir_pdf_a_word(str(ruta_pdf), ruta_guardado, modo="auto")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == '1':
            ruta = input("Ingresa la ruta del archivo PDF: ").strip().strip('"')
            destino = input("Ruta de destino (Enter para misma ubicación): ").strip().strip('"')
            try:
                convertir_pdf_a_word(ruta, destino if destino else None, modo="auto")
            except Exception as e:
                print(f"❌ Error: {e}")

        elif opcion == '5':
            ruta = input("Ingresa la ruta del archivo PDF (escaneado): ").strip().strip('"')
            destino = input("Ruta de destino (Enter para misma ubicación): ").strip().strip('"')
            try:
                convertir_pdf_a_word(ruta, destino if destino else None, modo="ocr")
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == '2':
            print("Ingresa las rutas de los PDFs (una por línea, línea vacía para terminar):")
            rutas = []
            while True:
                ruta = input("  > ").strip().strip('"')
                if not ruta:
                    break
                rutas.append(ruta)
            
            if rutas:
                destino = input("Carpeta de destino (Enter para misma ubicación): ").strip().strip('"')
                convertir_multiples_pdfs(rutas, destino if destino else None)
            else:
                print("⚠️ No se ingresaron archivos.")
        
        elif opcion == '3':
            carpeta = input("Ingresa la ruta de la carpeta con PDFs: ").strip().strip('"')
            destino = input("Carpeta de destino (Enter para misma ubicación): ").strip().strip('"')
            try:
                convertir_carpeta(carpeta, destino if destino else None)
            except Exception as e:
                print(f"❌ Error: {e}")
        
        elif opcion == '4':
            print("\n👋 ¡Hasta luego!")
            break
        
        else:
            print("⚠️ Opción no válida. Intenta de nuevo.")
        
        print("\n" + "-" * 50)
        try:
            continuar = input("¿Realizar otra conversión? (s/n): ").strip().lower()
        except KeyboardInterrupt:
            print("\n\n👋 ¡Hasta luego!")
            return
        if continuar != 's':
            print("\n👋 ¡Hasta luego!")
            break


def main():
    """Función principal del programa"""
    # Si se pasan argumentos por línea de comandos, usarlos directamente
    if len(sys.argv) > 1:
        args = sys.argv[1:]
        modo = "auto"

        # Flags simples
        if "--ocr" in args:
            modo = "ocr"
            args = [a for a in args if a != "--ocr"]
        if "--directo" in args:
            modo = "directo"
            args = [a for a in args if a != "--directo"]

        archivos_pdf = args
        
        # Verificar si el último argumento es una carpeta de destino
        if os.path.isdir(archivos_pdf[-1]) and len(archivos_pdf) > 1:
            carpeta_destino = archivos_pdf[-1]
            archivos_pdf = archivos_pdf[:-1]
        else:
            carpeta_destino = None
        
        # Si es un solo archivo
        if len(archivos_pdf) == 1:
            ruta = archivos_pdf[0]
            # Verificar si es una carpeta
            if os.path.isdir(ruta):
                convertir_carpeta(ruta, carpeta_destino)
            else:
                convertir_pdf_a_word(ruta, carpeta_destino, modo=modo)
        else:
            convertir_multiples_pdfs(archivos_pdf, carpeta_destino)
    else:
        # Modo interactivo
        menu_interactivo()


if __name__ == "__main__":
    main()
