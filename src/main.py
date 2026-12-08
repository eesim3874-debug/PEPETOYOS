import os
import sys
import time
import threading
import pyperclip
import cv2
import numpy as np
import pytesseract
from playwright.sync_api import sync_playwright
import customtkinter as ctk
from PIL import Image

# --- CONFIGURACIÓN DE RUTAS (Para el ejecutable empaquetado) ---
def resource_path(relative_path):
    """ Obtiene la ruta absoluta al recurso, funciona para desarrollo y para PyInstaller """
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# --- LÓGICA DE AUTOMATIZACIÓN Y OCR ---
def procesar_consulta(url, callback_status):
    try:
        with sync_playwright() as p:
            # Se usa Chromium sin cabeza para mayor velocidad, pero puedes cambiar a headless=False para depurar
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            callback_status("Cargando sitio web...")
            page.goto(url, timeout=60000)
            
            # --- 1. Capturar el Captcha ---
            callback_status("Localizando captcha...")
            # Selector basado en la imagen proporcionada (ajustar si es necesario)
            captcha_element = page.locator("img[src*='captcha']").first 
            captcha_element.wait_for(state="visible", timeout=10000)
            captcha_bytes = captcha_element.screenshot()
            nparr = np.frombuffer(captcha_bytes, np.uint8)
            img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)

            # --- 2. Preprocesamiento de Imagen para OCR ---
            callback_status("Procesando imagen del captcha...")
            # Convertir a escala de grises
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            # Aplicar umbralización para resaltar el texto
            _, thresh = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY_INV)
            # Operaciones morfológicas para limpiar el ruido de fondo
            kernel = np.ones((2, 2), np.uint8)
            cleaned = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
            
            # --- 3. OCR con Tesseract ---
            callback_status("Reconociendo texto (OCR)...")
            # Se configura Tesseract para que solo busque caracteres alfanuméricos en mayúsculas
            custom_config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789'
            # Usar la ruta de Tesseract si está instalado en Windows (el usuario debe tenerlo)
            # En un entorno ideal, se empaqueta el binario de Tesseract, pero eso aumenta el peso.
            pytesseract.pytesseract.tesseract_cmd = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
            texto_captcha = pytesseract.image_to_string(cleaned, config=custom_config).strip()
            
            # Limpieza final del texto (eliminar espacios y caracteres extraños)
            texto_captcha = ''.join(e for e in texto_captcha if e.isalnum())
            
            if not texto_captcha:
                raise ValueError("No se pudo reconocer el texto del captcha.")

            # --- 4. Copiar al Portapapeles ---
            pyperclip.copy(texto_captcha)
            callback_status(f"Éxito: Código '{texto_captcha}' copiado al portapapeles.")
            
            # --- 5. Rellenar el campo (Opcional, según lo solicitado) ---
            # Si el usuario quiere que se rellene automáticamente, se localiza el input y se escribe.
            # El usuario mencionó "si el sujeto presiona el botón rellenar codigo se llena el campo"
            # Aquí simulamos esa acción.
            try:
                input_field = page.locator("input[name*='captcha'], input[placeholder*='caracteres']").first
                input_field.fill(texto_captcha)
                callback_status("Campo de verificación rellenado automáticamente.")
            except Exception as e:
                callback_status("No se pudo rellenar el campo automáticamente. El código está en el portapapeles.")

            browser.close()
            
    except Exception as e:
        callback_status(f"Error: {str(e)}")

# --- INTERFAZ GRÁFICA ---
class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Consulta IMEI Colombia - Automatización")
        self.geometry("600x400")
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.label_status = ctk.CTkLabel(self, text="Listo para iniciar.", font=("Arial", 14))
        self.label_status.pack(pady=20)

        self.btn_start = ctk.CTkButton(self, text="▶ Iniciar Proceso (Abrir Web y Resolver Captcha)", command=self.start_process)
        self.btn_start.pack(pady=10, padx=20, fill="x")

        self.btn_copy = ctk.CTkButton(self, text="📋 Copiar Código del Portapapeles", command=self.copy_to_clipboard)
        self.btn_copy.pack(pady=10, padx=20, fill="x")

        self.textbox_result = ctk.CTkTextbox(self, height=100)
        self.textbox_result.pack(pady=10, padx=20, fill="both", expand=True)

    def update_status(self, message):
        self.label_status.configure(text=message)
        self.textbox_result.insert("end", message + "\n")
        self.textbox_result.see("end")

    def start_process(self):
        self.btn_start.configure(state="disabled")
        self.textbox_result.delete("1.0", "end")
        self.update_status("Iniciando automatización...")
        # Ejecutar en un hilo separado para no congelar la interfaz
        threading.Thread(target=procesar_consulta, args=("https://www.imeicolombia.com.co/", self.update_status), daemon=True).start()

    def copy_to_clipboard(self):
        try:
            code = pyperclip.paste()
            if code:
                self.update_status(f"Código en portapapeles: {code}")
                self.clipboard_clear()
                self.clipboard_append(code)
                self.update_status("¡Código copiado de nuevo al portapapeles del sistema!")
            else:
                self.update_status("El portapapeles está vacío.")
        except Exception as e:
            self.update_status(f"Error al copiar: {e}")

if __name__ == "__main__":
    app = App()
    app.mainloop()