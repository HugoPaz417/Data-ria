import requests

def fjInsolvenciaSearch(cedula: str, nombre: str):
    url = "https://consultas.funcionjudicial.gob.ec/eSatjeExterna/api/m_1004/p1_LAI"
    headers = {
        "Content-Type": "application/json",
        "Origin": "https://consultas.funcionjudicial.gob.ec",
        "Referer": "https://consultas.funcionjudicial.gob.ec/eSatjeExterna/insolvencia",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
    }
    payload = {
        "identificacionDemandado": cedula,
        "nombreDemandado": nombre
    }

    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=15)
        data = resp.json()

        if data.get("codigo") == "500":
            return {"ok": False, "error": data.get("mensaje", "Error en servicio externo")}
        if not data or "No existe resultados" in str(data):
            return {"ok": True, "has_records": False}

        return {"ok": True, "has_records": True, "data": data}
    except Exception as e:
        return {"ok": False, "error": str(e), "has_records": False}
