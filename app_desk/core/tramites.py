import json
import datetime
from pathlib import Path
from werkzeug.utils import secure_filename
from core.cedula import validar_cedula
import os
from docx import Document
from docx.shared import Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ------------------------------
# CONFIGURACIÓN GLOBAL
# ------------------------------

RUTAS_TRAMITES = {
    "Poder Especial": "Tramites/plantillas/poder_especial.json",
    "Declaración Juramentada": "Tramites/plantillas/declaracion_jurada.json",
    "Certificación Digital": "Tramites/plantillas/certificacion_digital.json",
    "Cesión de Derechos": "Tramites/plantillas/cesion_derechos.json",
    "Compraventa": "Tramites/plantillas/compraventa.json",
    "Donación": "Tramites/plantillas/donacion.json"
}

ARCHIVO_GENERAL_TRAMITES = Path("Tramites/tramites.json")
ARCHIVO_CLIENTES = Path("DatosNotaria/Clientes/clientes.json")


# ------------------------------
# FUNCIONES AUXILIARES
# ------------------------------
DiccionarioCedula = {"1": "UNO", 
           "2": "DOS", 
           "3": "TRES", 
           "4": "CUATRO", 
           "5": "CINCO", 
           "6": "SEIS", 
           "7": "SIETE", 
           "8": "OCHO", 
           "9": "NUEVE",
           "0": "CERO"}  

def _guardar_json(ruta, contenido):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, 'w', encoding='utf-8') as f:
        json.dump(contenido, f, ensure_ascii=False, indent=2)


def _cargar_json(ruta):
    if ruta.exists():
        with open(ruta, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def _validar_datos_esenciales(cedula, nombres, apellidos, tramite_tipo):
    if not cedula or not nombres or not apellidos or not tramite_tipo:
        return {"ok": False, "error": "Faltan datos esenciales."}
    if not validar_cedula(cedula):
        return {"ok": False, "error": "Cédula inválida."}
    return {"ok": True}


# ------------------------------
# CREAR TRÁMITE
# ------------------------------

def crearTramite(cedula, nombres, apellidos, tramite_tipo, base_path):
    """
    Crea un nuevo trámite, guarda el archivo individual del cliente
    y actualiza el registro general en /Tramites/tramites.json.
    """
    valid = _validar_datos_esenciales(cedula, nombres, apellidos, tramite_tipo)
    if not valid["ok"]:
        return valid

    now = datetime.datetime.now()
    base = Path(base_path)
    target = base / str(now.year) / f"{now.month:02d}" / f"{now.day:02d}" / cedula / "tramites"
    target.mkdir(parents=True, exist_ok=True)

    filename = secure_filename(f"tramite_{tramite_tipo}_{cedula}_{now.strftime('%Y%m%d_%H%M%S')}.json")
    file_path = target / filename

    # Datos del trámite individual
    content = {
        "id_tramite": f"{tramite_tipo[:2].upper()}-{now.strftime('%Y%m%d%H%M%S')}",
        "cedula": cedula,
        "nombres": nombres,
        "apellidos": apellidos,
        "tipo": tramite_tipo,
        "fecha_creacion": now.isoformat(),
        "estado": "En proceso"
    }

    # Guardar trámite individual
    _guardar_json(file_path, content)

    # Guardar también en /Tramites/tramites.json
    tramites_general = _cargar_json(ARCHIVO_GENERAL_TRAMITES)
    tramites_general.append({
        "id_tramite": content["id_tramite"],
        "tipo_tramite": tramite_tipo,
        "estado": "En proceso",
        "fecha_creacion": now.isoformat(),
        "clientes_involucrados": [cedula],
        "descripcion_breve": f"Trámite tipo {tramite_tipo} generado el {now.strftime('%d/%m/%Y')}"
    })
    _guardar_json(ARCHIVO_GENERAL_TRAMITES, tramites_general)

    # Redirección automática según tipo
    redireccion = RUTAS_TRAMITES.get(tramite_tipo, None)

    return {
        "ok": True,
        "path": str(file_path),
        "redirect": str(redireccion) if redireccion else None
    }


# ------------------------------
# LISTAR TRÁMITES
# ------------------------------

def listarTramites(base_path):
    base = Path(base_path)
    items = []
    for root, _, files in os.walk(base):
        for f in files:
            if f.startswith("tramite_") and f.endswith(".json"):
                p = Path(root) / f
                # Estructura: /año/mes/día/cedula/tramites/archivo.json
                parts = p.parts
                cedula = parts[-5] if len(parts) >= 5 else ""
                fecha = "-".join(parts[-4:-1]) if len(parts) >= 4 else ""
                items.append({
                    "archivo": f,
                    "cedula": cedula,
                    "fecha": fecha,
                    "ruta": str(p)
                })
    return items


# ------------------------------
# ACCIÓN DE CONFIRMAR (BOTÓN)
# ------------------------------

def confirmarTramite(cedula, tramite_tipo, base_path):
    """
    Se ejecuta al pulsar el botón Confirmar en la interfaz.
    Verifica que todos los datos esenciales estén completos y redirige al tipo correspondiente.
    """
    # Buscar el trámite más reciente del cliente
    target_dir = Path(base_path)
    coincidencias = listarTramites(target_dir)
    coincidencias = [i for i in coincidencias if i["cedula"] == cedula and tramite_tipo in i["archivo"]]

    if not coincidencias:
        return {"ok": False, "error": "No se encontró un trámite pendiente de este tipo."}

    # Tomar el más reciente
    ultimo = sorted(coincidencias, key=lambda x: x["fecha"], reverse=True)[0]
    file_path = Path(ultimo["ruta"])
    with open(file_path, "r", encoding="utf-8") as f:
        datos = json.load(f)

    # Validar datos esenciales
    faltantes = [k for k in ["cedula", "nombres", "apellidos", "tipo"] if not datos.get(k)]
    if faltantes:
        return {"ok": False, "error": f"Faltan datos esenciales: {', '.join(faltantes)}"}

    # Actualizar estado
    datos["estado"] = "Confirmado"
    _guardar_json(file_path, datos)

    # Redirección según tipo
    redireccion = RUTAS_TRAMITES.get(tramite_tipo, None)

    return {
        "ok": True,
        "mensaje": f"Trámite {tramite_tipo} confirmado correctamente.",
        "redirect": str(redireccion) if redireccion else None
    }

# ------------------------------
# Generar Documento Word
# ------------------------------

def generar_documento_word(tramite_data, archivo_salida):
    doc = Document()

    # Título
    doc.add_heading('Trámite Notarial', 0).alignment = WD_ALIGN_PARAGRAPH.CENTER

    # Agregar datos del trámite
    doc.add_paragraph(f"Tipo de trámite: {tramite_data['tipo']}")
    doc.add_paragraph(f"Cédula: {tramite_data['cedula']}")
    doc.add_paragraph(f"Nombres: {tramite_data['nombres']}")
    doc.add_paragraph(f"Apellidos: {tramite_data['apellidos']}")

    # Detalles adicionales de los campos, por ejemplo:
    if 'datos_especificos' in tramite_data:
        doc.add_paragraph("Datos Específicos del trámite:")
        for key, value in tramite_data["datos_especificos"].items():
            doc.add_paragraph(f"{key}: {value}")

    # Guardar el archivo
    doc.save(archivo_salida)