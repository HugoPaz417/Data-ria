import json
import time
from pathlib import Path
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

CONFIG_FILE = Path(__file__).parent.parent / "data" / "config.json"
config = None

def get_config():
    global config
    if not config and CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                config = json.load(f)
        except Exception as e:
            print("Error al leer config.json:", e)
            config = {}
    return config

def init_driver():
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=chrome_options)

def buscar_procesos_sislaft(usuario=None, clave=None, cedula="", nombre=""):
    cfg = get_config()
    sis_user = usuario.strip() if usuario else cfg.get("cuenta", {}).get("sis_user", "").strip()
    sis_pass = clave.strip() if clave else cfg.get("cuenta", {}).get("sis_pass", "").strip()

    if not sis_user or not sis_pass:
        return {"ok": False, "error": "Usuario o clave no definidos"}

    driver = init_driver()
    try:
        driver.get("https://sislaft.uafe.gob.ec/sislaft/login/login.jsf")
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "frmAdmLogin:usuarioIdlog"))
        )
        driver.find_element(By.ID, "frmAdmLogin:usuarioIdlog").send_keys(sis_user)
        driver.find_element(By.NAME, "frmAdmLogin:j_idt37").send_keys(sis_pass)
        driver.find_element(By.ID, "frmAdmLogin:j_idt39").click()

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, "listMenuId2:11"))
        )
        driver.find_element(By.ID, "umSISLAFT-04").click()
        driver.find_element(By.ID, "listMenuId2:11").click()

        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.NAME, "frmListadoSentenciados:j_idt156"))
        )

        driver.find_element(By.NAME, "frmListadoSentenciados:j_idt156").send_keys(cedula)
        driver.find_element(By.NAME, "frmListadoSentenciados:j_idt158").send_keys(nombre)
        driver.find_element(By.NAME, "frmListadoSentenciados:idBotonBuscar").click()
        time.sleep(1)

        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.ID, "frmListadoSentenciados:tblLazy_data"))
        )

        empty_row = driver.find_element(
            By.CSS_SELECTOR, "#frmListadoSentenciados\\:tblLazy_data tr.ui-datatable-empty-message td"
        )

        if "No records found" in empty_row.text:
            return {"ok": True, "resultado": "No hay sentencias"}
        else:
            return {"ok": True, "resultado": "Sentencias encontradas"}

    except Exception as e:
        driver.save_screenshot("error_login.png")
        return {"ok": False, "error": str(e), "screenshot": "error_login.png"}
    finally:
        driver.quit()
