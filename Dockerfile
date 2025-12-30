# Imagen para ejecutar el conversor PDF->DOCX con OCR
FROM python:3.12-slim

# Paquetes del sistema necesarios para OCR de alta calidad
RUN apt-get update \ 
    && apt-get install -y --no-install-recommends \ 
        tesseract-ocr \ 
        tesseract-ocr-spa \ 
        ghostscript \ 
        qpdf \ 
        libglib2.0-0 \ 
        libjpeg-turbo-progs \ 
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN python -m pip install --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

COPY convertir_pdf_word.py /app/convertir_pdf_word.py

# Ajusta el límite de tamaño si lo necesitas (en MB)
ENV MAX_PDF_MB=200

ENTRYPOINT ["python", "/app/convertir_pdf_word.py"]
# Ejemplo de uso dentro del contenedor:
# docker run --rm -v "${PWD}:/data" convertir-pdf-word "./data/archivo.pdf"
