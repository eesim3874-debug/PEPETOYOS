# Automatización de Consulta IMEI - Colombia

Este proyecto automatiza la resolución del captcha en el portal de la CRC (imeicolombia.com.co) utilizando OCR y Playwright.

## Características
- Interfaz gráfica amigable.
- Resolución automática del captcha mediante OCR (Tesseract).
- Copia el código reconocido al portapapeles.
- Rellena el campo de verificación (si es posible).

## Requisitos
- **Tesseract OCR** instalado en el sistema (ruta por defecto: `C:\Program Files\Tesseract-OCR\tesseract.exe`).
- Windows 11.

## Cómo compilar
El proyecto está configurado para compilarse automáticamente mediante GitHub Actions. Cada vez que subas cambios a la rama `main`, se generará un nuevo ejecutable en la sección **Actions > Artifacts**.