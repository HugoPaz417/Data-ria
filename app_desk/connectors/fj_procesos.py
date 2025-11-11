import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

def init_driverE_SATJE():
    chrome_options = Options()
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=chrome_options)

def fjProcesosSearch(cedula: str, nombre_full: str):
    driver = init_driverE_SATJE()
    driver.get("https://procesosjudiciales.funcionjudicial.gob.ec/busqueda-filtros")

    partes = nombre_full.strip().split()
    nombres = " ".join(partes[:-2]) if len(partes) > 2 else partes[0]
    apellidos = " ".join(partes[-2:]) if len(partes) > 1 else ""

    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "mat-input-3"))
        )
        driver.find_element(By.ID, "mat-input-3").send_keys(cedula)
        driver.find_element(By.ID, "mat-input-4").send_keys(f"{nombres} {apellidos}")

        boton_buscar = driver.find_element(By.CSS_SELECTOR, "button.boton-buscar")
        boton_buscar.click()

        # Esperar snackbar de respuesta (máx 10s)
        try:
            snackbar = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.mat-mdc-snack-bar-label"))
            )
            if "La consulta no devolvió resultados." in snackbar.text:
                return {"ok": True, "has_records": False, "fuente": "E-SATJE 2020"}
        except:
            # Si no aparece snackbar, asumimos que hay resultados
            return {"ok": True, "has_records": True, "fuente": "E-SATJE 2020"}

    except Exception as e:
        driver.save_screenshot("error_fj.png")
        return {"ok": False, "error": str(e), "fuente": "E-SATJE 2020"}

    finally:
        driver.quit()