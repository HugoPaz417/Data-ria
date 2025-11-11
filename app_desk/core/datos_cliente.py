import os
import json

def guardar_cliente(base_path, cliente):
    cedula = cliente["cedula"]
    prov = cedula[:2]
    sub = cedula[2:4]
    
    ruta_carpeta = os.path.join(base_path, "DatosClientes", prov, sub)
    os.makedirs(ruta_carpeta, exist_ok=True)
    
    archivo = os.path.join(ruta_carpeta, "clientes.json")
    if os.path.exists(archivo):
        with open(archivo, "r", encoding="utf-8") as f:
            data = json.load(f)
    else:
        data = []
    
    # Evitar duplicados
    for c in data:
        if c["cedula"] == cedula:
            c.update(cliente)
            break
    else:
        data.append(cliente)
    
    with open(archivo, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

def buscar_cliente(base_path, cedula):
    prov = cedula[:2]
    sub = cedula[2:4]
    
    archivo = os.path.join(base_path, "DatosClientes", prov, sub, "clientes.json")
    if not os.path.exists(archivo):
        return None
    
    with open(archivo, "r", encoding="utf-8") as f:
        data = json.load(f)
    
    for c in data:
        if c["cedula"] == cedula:
            return c
    return None