# ===== Librerías estándar =====
import os
import json
import requests
import zipfile
import shutil
from pathlib import Path
import re
# ===== PyQt5 =====
from updates import update
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QPushButton, QStackedWidget, QLineEdit, QTextEdit, QComboBox,
    QTableWidget, QTableWidgetItem, QFormLayout, QLabel, QDateEdit, QMessageBox, QLabel,
    QSizePolicy
)
from PyQt5.QtGui import QIntValidator, QRegExpValidator
from PyQt5.QtCore import QRegExp, QDate, QTimer, Qt

# ===== Módulos del proyecto =====
from updates.update import UpdateThread, VERSION_FILE
from ui.config_dialog import config_dialog
from core.cedula import validar_cedula
from core.tramites import crearTramite, listarTramites, confirmarTramite, generar_documento_word
from core.datos_cliente import guardar_cliente, buscar_cliente
from connectors.fj_procesos import fjProcesosSearch
from connectors.fj_insolvencia import fjInsolvenciaSearch

CONFIG_FILE = "config.json"

# ===== Modelo de campos dinámicos por tipo =====
# Cada item es: ("Etiqueta", "tipo_widget", "opciones/opcional")
FORM_MODELS = {
    
    "Poderes notariales": [
        ("Poderdante (nombre completo)", "text"),
        ("Apoderado (nombre completo)", "text"),
        ("Objeto del poder", "text"),
        ("Carácter", "combo", ["Revocable", "Irrevocable"]),
        ("Vehículo - Marca", "text"),
        ("Vehículo - Modelo", "text"),
        ("Vehículo - Placa", "text"),
        ("Vehículo - Motor", "text"),
        ("Vehículo - Chasis", "text"),
    ],
    "Declaraciones juramentadas": [
        ("Declarante(s)", "text"),
        ("Contenido de la declaración", "multiline"),
        ("Fecha del hecho/declaración", "date"),
        ("Testigos (coma separada)", "text"),
    ],
    "Compraventa y donación de bienes inmuebles": [
        ("Dirección / Identificación del bien", "text"),
        ("Clave catastral", "text"),
        ("Precio (USD)", "bubble"),
        ("Forma de pago", "text"),
        ("Tipo de acto", "combo", ["Compraventa", "Donación"]),
    ],
    "Autenticación de documentos": [
        ("Tipo de documento", "text"),
        ("N°/Referencia del documento", "text"),
        ("Observaciones", "multiline"),
    ],
    "Certificación de documentos": [
        ("Entidad/Portal", "text"),
        ("URL o Código de verificación", "text"),
        ("Resultado de la verificación", "multiline"),
    ],
    "Reconocimiento de firmas": [
        ("Firmante(s)", "text"),
        ("Documento a firmar", "text"),
        ("Observaciones", "multiline"),
    ],
    "Testamentos y herencias": [
        ("Tipo (Testamento / Posesión efectiva / Partición)", "combo", ["Testamento", "Posesión efectiva", "Partición"]),
        ("Causante / titular", "text"),
        ("Herederos / Beneficiarios", "multiline"),
        ("Bienes inventariados (resumen)", "multiline"),
    ],
    "Trámites societarios y empresariales": [
        ("Razón social", "text"),
        ("RUC", "text"),
        ("Tipo de acto", "combo", ["Constitución", "Aclaratoria/Ampliatoria", "Nombramiento", "Poder"]),
    ],
    "Actos de familia": [
        ("Tipo", "combo", ["Unión de hecho", "Divorcio por mutuo consentimiento", "Acuerdo patrimonial"]),
        ("Intervinientes", "multiline"),
        ("Domicilio común / Dirección", "text"),
        ("Fecha de inicio/efecto", "date"),
    ],
    "Otros actos notariales": [
        ("Descripción", "multiline")
    ]
}
FORM_MODELS_COMUNES = {
    "Cédula": ["Cédula del cliente", "text"],  # Número de cédula
    "Nombres": ["Nombres completos", "text"],  # Nombres del cliente
    "Apellidos": ["Apellidos completos", "text"],  # Apellidos del cliente
    "Dirección": ["Dirección", "text"],  # Dirección de contacto
    "Teléfono": ["Teléfono de contacto", "text"],  # Teléfono de contacto
    "Correo electrónico": ["Correo electrónico", "text"],  # Correo del cliente
    "Fecha de nacimiento": ["Fecha de nacimiento", "date"],  # Fecha de nacimiento
    "Estado civil": ["Estado civil", "combo", ["Soltero", "Casado", "Divorciado", "Viudo"]],  # Estado civil
}

SERVICIOS_NOTARIALES = {
    "Actos y Contratos": {
        "Compraventa de bienes": [
            ("Tipo de bien", "combo", ["Inmueble", "Mueble", "Vehículo"]),
            ("Descripción del bien", "text"),
            ("Precio (USD)", "text"),
            ("Forma de pago", "text"),
        ],
        "Donación": [
            ("Donante", "text"),
            ("Donatario", "text"),
            ("Descripción del bien", "text"),
        ],
        "Arrendamiento": [
            ("Arrendador", "text"),
            ("Arrendatario", "text"),
            ("Dirección del bien", "text"),
            ("Valor del arriendo", "text"),
            ("Plazo", "text"),
        ],
    },
    "Poderes y Mandatos": {
        "Poder General": [
            ("Poderdante", "text"),
            ("Apoderado", "text"),
            ("Alcance", "combo", ["Amplio", "Limitado"]),
        ],
        "Poder Especial": [
            ("Poderdante", "text"),
            ("Apoderado", "text"),
            ("Objeto específico", "text"),
        ],
        "Procuración Judicial": [
            ("Poderdante", "text"),
            ("Abogado apoderado", "text"),
            ("Tipo de proceso", "text"),
        ],
    },
    "Actos de Familia": {
        "Unión de hecho": [
            ("Compañero 1", "text"),
            ("Compañero 2", "text"),
            ("Fecha de inicio", "date"),
        ],
        "Divorcio por mutuo consentimiento": [
            ("Cónyuge 1", "text"),
            ("Cónyuge 2", "text"),
            ("Hijos", "multiline"),
        ],
        "Acuerdo patrimonial": [
            ("Descripción", "multiline"),
            ("Bienes involucrados", "multiline"),
        ],
    },
    "Testamentos y Sucesiones": {
        "Testamento": [
            ("Testador", "text"),
            ("Herederos", "multiline"),
            ("Bienes", "multiline"),
        ],
        "Posesión efectiva": [
            ("Causante", "text"),
            ("Herederos", "multiline"),
            ("Fecha defunción", "date"),
        ],
        "Partición de bienes": [
            ("Herederos", "multiline"),
            ("Bienes a particionar", "multiline"),
        ],
    },
}

class VerificadorApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Procesos notariales")
        self.resize(1000, 600)

        # Configuración inicial
        self.config = self.load_config()

        # Central + layouts
        central = QWidget()
        outer_layout = QVBoxLayout(central)   # Layout para notificación + contenido
        header_layout = QHBoxLayout()         # Layout para la cabecera
        content_layout = QHBoxLayout()        # Layout para el contenido

        # NOTIFICACIÓN GLOBAL (barra superior)
        self.notification_label = QLabel("", self)
        self.notification_label.setAlignment(Qt.AlignCenter)
        self.notification_label.setVisible(False)
        self.notification_label.setFixedHeight(36)
        self.notification_label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.notification_label.setContentsMargins(8, 4, 8, 4)
        outer_layout.addWidget(self.notification_label)

        # CABECERA: Título centrado, botones a la derecha
        title = QLabel("Sistema de Trámites notariales")
        title.setStyleSheet("font-weight:600; font-size:16px;")
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        title.setAlignment(Qt.AlignCenter)

        # Botones de actualizar y configuración
        self.btn_actualizar = QPushButton("Actualizar")
        self.btn_actualizar.setFixedWidth(120)
        self.btn_actualizar.clicked.connect(self.iniciar_actualizacion)

        self.btnConfig = QPushButton("Configuración ⚙️")
        self.btnConfig.setFixedWidth(120)
        self.btnConfig.clicked.connect(self.abrir_config)

        header_layout.addWidget(title)
        header_layout.addWidget(self.btn_actualizar)
        header_layout.addWidget(self.btnConfig)
        outer_layout.addLayout(header_layout)

        # MENÚ LATERAL
        left_column = QVBoxLayout()
        self.menu = QListWidget()
        self.menu.addItem("🔎  Buscar procesos")
        self.menu.addItem("📝  Crear trámite")
        self.menu.addItem("📁  Buscar trámites")
        self.menu.setFixedWidth(220)
        self.menu.currentRowChanged.connect(self.cambiar_panel)

        footer_small = QWidget()
        footer_layout = QHBoxLayout(footer_small)
        footer_layout.setContentsMargins(6, 6, 6, 6)
        footer_layout.addStretch(1)

        left_column.addWidget(self.menu)
        left_column.addStretch()
        left_column.addWidget(footer_small)

        menu_widget = QWidget()
        menu_widget.setLayout(left_column)

        # STACKED (área principal)
        self.stacked = QStackedWidget()
        self.stacked.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        content_layout.addWidget(menu_widget)
        content_layout.addWidget(self.stacked, 1)
        outer_layout.addLayout(content_layout)
        self.setCentralWidget(central)

        # Paneles
        self.panel_buscar()
        self.panel_crear()
        self.panel_listar()
        self.panel_formulario()

        outer_layout.addLayout(content_layout)
        self.setCentralWidget(central)
    
    def iniciar_actualizacion(self):
        """Inicia el proceso de actualización"""
        try:
            # 1. Leer versión local
            version_path = "version.json"
            if not os.path.exists(version_path):
                self.notificacion("❌ No se encontró version.json", tipo="error")
                return

            with open(version_path, "r", encoding="utf-8") as f:
                version_local = json.load(f)

            self.notificacion(f"ℹ️ Versión actual: {version_local['version']}", tipo="info")

            # 2. Obtener versión remota desde GitHub
            try:
                # Leer el mismo archivo remoto para comparar versión
                github_url = "https://raw.githubusercontent.com/HugoPaz417/Data-ria/master/version.json"
                response = requests.get(github_url, timeout=5)
                response.raise_for_status()
                version_remota = response.json()

                # 3. Comparar versiones
                if version_remota["version"] > version_local["version"]:
                    reply = QMessageBox.question(
                        self,
                        "Nueva actualización disponible",
                        f"Versión actual: {version_local['version']}\n"
                        f"Nueva versión: {version_remota['version']}\n"
                        f"Cambios: {version_remota['description']}\n\n"
                        "¿Desea actualizar ahora?",
                        QMessageBox.Yes | QMessageBox.No
                    )

                    if reply == QMessageBox.Yes:
                        self.descargar_actualizacion(version_remota["download_url"], version_remota["version"])
                else:
                    self.notificacion(f"✅ Ya tienes la última versión ({version_local['version']})", tipo="success")

            except requests.exceptions.ConnectionError:
                self.notificacion("❌ No hay conexión a internet", tipo="error")
            except Exception as e:
                self.notificacion(f"❌ Error al verificar: {str(e)}", tipo="error")

        except Exception as e:
            self.notificacion(f"❌ Error: {str(e)}", tipo="error")

    def descargar_actualizacion(self, download_url, nueva_version):
        """Descarga e instala la actualización"""
        try:
            self.notificacion("⏳ Descargando actualización...", tipo="info")

            # 1. Descargar archivo ZIP
            response = requests.get(download_url, stream=True, timeout=30)
            response.raise_for_status()

            # 2. Guardar archivo
            update_file = "actualizacion.zip"
            with open(update_file, "wb") as f:
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)

            self.notificacion("⏳ Instalando actualización...", tipo="info")

            # 3. Descomprimir
            with zipfile.ZipFile(update_file, 'r') as zip_ref:
                zip_ref.extractall("temp_update")

            # 4. Copiar archivos (asume estructura: temp_update/app_desk/*)
            temp_dir = "temp_update/app_desk"
            if os.path.exists(temp_dir):
                for item in os.listdir(temp_dir):
                    src = os.path.join(temp_dir, item)
                    dst = item
                    if os.path.isdir(src):
                        if os.path.exists(dst):
                            shutil.rmtree(dst)
                        shutil.copytree(src, dst)
                    else:
                        shutil.copy2(src, dst)

            # 5. Actualizar version.json local
            with open("version.json", "r", encoding="utf-8") as f:
                config = json.load(f)
            config["version"] = nueva_version
            with open("version.json", "w", encoding="utf-8") as f:
                json.dump(config, f, ensure_ascii=False, indent=2)

            # 6. Limpiar temporales
            shutil.rmtree("temp_update", ignore_errors=True)
            os.remove(update_file)

            QMessageBox.information(
                self,
                "Actualización completada",
                f"✅ Actualización a v{nueva_version} instalada correctamente.\n\n"
                "Por favor, reinicie la aplicación."
            )
            self.notificacion("✅ Actualización completada", tipo="success")

        except Exception as e:
            self.notificacion(f"❌ Error al actualizar: {str(e)}", tipo="error")
            QMessageBox.critical(self, "Error", f"No se pudo descargar la actualización:\n{str(e)}")

    def load_config(self):
        """Carga la configuración desde un archivo JSON"""
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        return {"base_path": "data/tramites", "sis_user": "", "sis_pass": ""}
    
    def notificacion(self, mensaje, tipo="info"):
        """Muestra una notificación temporal en la ventana principal."""
        if tipo == "info":
            color = "#2196F3"  # Azul
        elif tipo == "success":
            color = "#4CAF50"  # Verde
        elif tipo == "error":
            color = "#f44336"  # Rojo
        else:
            color = "#2196F3"  # Azul por defecto

        # Actualiza la etiqueta y la muestra temporalmente
        self.notification_label.setStyleSheet(
            f"background-color: {color}; color: white; font-weight: bold; padding: 5px; border-radius: 6px;"
        )
        self.notification_label.setText(mensaje.strip())
        self.notification_label.setFixedWidth(mensaje.__len__() * 7)
        self.notification_label.setVisible(True)
        QTimer.singleShot(5000, lambda: self.notification_label.setVisible(False))  # Oculta después de 5 segundos
    # ---------------------
    # PANEL: Buscar procesos
    # ---------------------
    def panel_buscar(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)

        # Usamos un FormLayout para alinear etiquetas y campos
        form = QFormLayout()
        form.setLabelAlignment(Qt.AlignRight)
        form.setFormAlignment(Qt.AlignLeft | Qt.AlignTop)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(10)

        # Campos
        self.bus_cedula = QLineEdit()
        self.bus_cedula.setPlaceholderText("Cédula (10 dígitos)")
        self.bus_cedula.setMaxLength(10)
        self.bus_cedula.setValidator(QIntValidator())

        self.bus_nombres = QLineEdit()
        self.bus_nombres.setPlaceholderText("Nombres")

        self.bus_apellidos = QLineEdit()
        self.bus_apellidos.setPlaceholderText("Apellidos")

        form.addRow("Cédula:", self.bus_cedula)
        form.addRow("Nombres:", self.bus_nombres)
        form.addRow("Apellidos:", self.bus_apellidos)

        # Botones (alineados al centro/derecha)
        btn_layout = QHBoxLayout()
        btn_layout.addStretch(1)

        btn_limpiar = QPushButton("Limpiar")
        btn_limpiar.setFixedHeight(32)
        btn_limpiar.setFixedWidth(90)
        btn_limpiar.clicked.connect(lambda: (self.bus_cedula.clear(), self.bus_nombres.clear(), self.bus_apellidos.clear()))

        btn_buscar = QPushButton("Buscar")
        btn_buscar.setFixedHeight(32)
        btn_buscar.setFixedWidth(120)
        btn_buscar.clicked.connect(self.buscar_procesos)

        btn_layout.addWidget(btn_limpiar)
        btn_layout.addSpacing(8)
        btn_layout.addWidget(btn_buscar)

        # Ensamblar
        layout.addLayout(form)
        layout.addSpacing(8)
        layout.addLayout(btn_layout)
        layout.addStretch(1)

        panel.setLayout(layout)
        self.stacked.addWidget(panel)

    def buscar_procesos(self):
        cedula = self.bus_cedula.text().strip()
        nombres = self.bus_nombres.text().strip()
        apellidos = self.bus_apellidos.text().strip()
        nombre_full = f"{nombres} {apellidos}"

        if not validar_cedula(cedula):
            self.notificacion("❌ Cédula inválida", tipo="error")
            return

        res_fj = fjProcesosSearch(cedula, nombre_full)
        mensajes = []

        if res_fj.get("ok"):
            if res_fj.get("has_records"):
                self.notificacion(f"{res_fj['fuente']}: Se encontraron procesos asociados", tipo="success")
            else:
                self.notificacion(f"{res_fj['fuente']}: No se encontraron procesos asociados", tipo="info")
        else:
            self.notificacion(f"{res_fj['fuente']}: Error en la búsqueda ({res_fj.get('error')})", tipo="error")

    # ---------------------
    # PANEL: Crear trámite
    # ---------------------
    def panel_crear(self):
        """Panel dividido en dos partes: Guardar Cliente y Crear Trámite"""
        panel = QWidget()
        main_layout = QVBoxLayout(panel)

        # ===== SECCIÓN 1: GUARDAR/EDITAR CLIENTE =====
        cliente_group = QWidget()
        cliente_layout = QVBoxLayout(cliente_group)
        
        cliente_title = QLabel("1. Datos del Cliente")
        cliente_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #2B7BE4;")
        cliente_layout.addWidget(cliente_title)

        form_cliente = QFormLayout()
        form_cliente.setLabelAlignment(Qt.AlignRight)
        form_cliente.setHorizontalSpacing(16)
        form_cliente.setVerticalSpacing(10)

        # Campos del cliente
        self.cre_cedula = QLineEdit()
        self.cre_cedula.setPlaceholderText("Cédula (10 dígitos)")
        self.cre_cedula.setMaxLength(10)
        self.cre_cedula.setValidator(QIntValidator())

        self.cre_nombres = QLineEdit()
        self.cre_nombres.setPlaceholderText("Nombres completos")

        self.cre_apellidos = QLineEdit()
        self.cre_apellidos.setPlaceholderText("Apellidos completos")

        self.cre_direccion = QLineEdit()
        self.cre_direccion.setPlaceholderText("Dirección de residencia")

        self.cre_telefono = QLineEdit()
        self.cre_telefono.setPlaceholderText("Teléfono (números)")
        self.cre_telefono.setValidator(QIntValidator())

        self.cre_email = QLineEdit()
        self.cre_email.setPlaceholderText("correo@ejemplo.com")

        self.cre_fecha_nac = QDateEdit()
        self.cre_fecha_nac.setCalendarPopup(True)
        self.cre_fecha_nac.setDisplayFormat("dd/MM/yyyy")
        self.cre_fecha_nac.setDate(QDate.currentDate())

        self.cre_estado_civil = QComboBox()
        self.cre_estado_civil.addItems(["Soltero", "Casado", "Divorciado", "Viudo"])

        form_cliente.addRow("Cédula:", self.cre_cedula)
        form_cliente.addRow("Nombres:", self.cre_nombres)
        form_cliente.addRow("Apellidos:", self.cre_apellidos)
        form_cliente.addRow("Dirección:", self.cre_direccion)
        form_cliente.addRow("Teléfono:", self.cre_telefono)
        form_cliente.addRow("Correo:", self.cre_email)
        form_cliente.addRow("Fecha nacimiento:", self.cre_fecha_nac)
        form_cliente.addRow("Estado civil:", self.cre_estado_civil)

        cliente_layout.addLayout(form_cliente)

        # Botones cliente
        btn_buscar_layout = QHBoxLayout()
        self.btn_buscar_cliente = QPushButton("🔍 Buscar cliente")
        self.btn_buscar_cliente.setFixedHeight(30)
        self.btn_buscar_cliente.clicked.connect(self.buscar_cliente_ui)

        self.btn_guardar_cliente = QPushButton("💾 Guardar cliente")
        self.btn_guardar_cliente.setFixedHeight(30)
        self.btn_guardar_cliente.clicked.connect(self.guardar_cliente_ui)

        btn_buscar_layout.addWidget(self.btn_buscar_cliente)
        btn_buscar_layout.addStretch()
        btn_buscar_layout.addWidget(self.btn_guardar_cliente)
        cliente_layout.addLayout(btn_buscar_layout)

        main_layout.addWidget(cliente_group)
        main_layout.addSpacing(16)

        # ===== SECCIÓN 2: CREAR TRÁMITE =====
        tramite_group = QWidget()
        tramite_layout = QVBoxLayout(tramite_group)

        tramite_title = QLabel("2. Crear Trámite")
        tramite_title.setStyleSheet("font-weight: bold; font-size: 13px; color: #2B7BE4;")
        tramite_layout.addWidget(tramite_title)

        form_tramite = QFormLayout()
        form_tramite.setLabelAlignment(Qt.AlignRight)
        form_tramite.setHorizontalSpacing(16)
        form_tramite.setVerticalSpacing(10)

        self.tramite_tipo = QComboBox()
        self.tramite_tipo.addItems([
            "Actos y Contratos con Cuantía Determinada",
            "De las Sociedades",
            "Actos Contratos y Diligencia con Cuantía Indeterminada",
            "Poderes, Procuraciones Judiciales y Contratos de Mandato",
            "Declaratoria de Propiedad Horizontal",
            "Remates Voluntarios",
            "Actos Contratos y Diligencias Notariales con Tarifas Especiales"
        ])

        form_tramite.addRow("Tipo de trámite:", self.tramite_tipo)
        tramite_layout.addLayout(form_tramite)

        # Botón crear trámite
        btn_tramite_layout = QHBoxLayout()
        btn_tramite_layout.addStretch()
        self.btn_crear_tramite = QPushButton("✏️ Crear trámite")
        self.btn_crear_tramite.setFixedHeight(30)
        self.btn_crear_tramite.setFixedWidth(150)
        self.btn_crear_tramite.clicked.connect(self.crear_tramite_ui)
        btn_tramite_layout.addWidget(self.btn_crear_tramite)
        tramite_layout.addLayout(btn_tramite_layout)

        main_layout.addWidget(tramite_group)
        main_layout.addStretch()

        panel.setLayout(main_layout)
        self.stacked.addWidget(panel)

    def validar_email(self, email):
        """Valida que el email tenga estructura correcta"""
        patron = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return re.match(patron, email) is not None

    def buscar_cliente_ui(self):
        """Busca cliente por cédula y carga sus datos"""
        cedula = self.cre_cedula.text().strip()
        if len(cedula) != 10:
            self.notificacion("❌ Cédula inválida (10 dígitos)", tipo="error")
            return

        cliente = buscar_cliente(self.config["base_path"], cedula)
        if cliente:
            self.cre_nombres.setText(cliente.get("nombres", ""))
            self.cre_apellidos.setText(cliente.get("apellidos", ""))
            self.cre_direccion.setText(cliente.get("direccion", ""))
            self.cre_telefono.setText(cliente.get("telefono", ""))
            self.cre_email.setText(cliente.get("email", ""))
            
            # Cargar fecha de nacimiento
            fecha_nac = cliente.get("fecha_nacimiento", "")
            if fecha_nac:
                try:
                    self.cre_fecha_nac.setDate(QDate.fromString(fecha_nac, "yyyy-MM-dd"))
                except:
                    pass
            
            self.cre_estado_civil.setCurrentText(cliente.get("estado_civil", "Soltero"))
            self.notificacion("✅ Cliente encontrado y datos cargados", tipo="success")
        else:
            self.notificacion("ℹ️ Cliente no encontrado. Ingrese los datos y guarde.", tipo="info")

    def guardar_cliente_ui(self):
        """Valida y guarda los datos del cliente"""
        cedula = self.cre_cedula.text().strip()
        nombres = self.cre_nombres.text().strip()
        apellidos = self.cre_apellidos.text().strip()
        direccion = self.cre_direccion.text().strip()
        telefono = self.cre_telefono.text().strip()
        email = self.cre_email.text().strip()
        fecha_nac = self.cre_fecha_nac.date().toString("yyyy-MM-dd")
        estado_civil = self.cre_estado_civil.currentText()

        # Validaciones
        if not all([cedula, nombres, apellidos, direccion, telefono]):
            self.notificacion("❌ Complete todos los campos obligatorios", tipo="error")
            return

        if len(cedula) != 10 or not cedula.isdigit():
            self.notificacion("❌ Cédula debe tener 10 dígitos", tipo="error")
            return

        if email and not self.validar_email(email):
            self.notificacion("❌ Formato de correo inválido", tipo="error")
            return

        # Guardar cliente
        try:
            cliente_data = {
                "cedula": cedula,
                "nombres": nombres,
                "apellidos": apellidos,
                "direccion": direccion,
                "telefono": telefono,
                "email": email,
                "fecha_nacimiento": fecha_nac,
                "estado_civil": estado_civil
            }
            guardar_cliente(self.config["base_path"], cliente_data)
            self.notificacion("✅ Cliente guardado correctamente", tipo="success")
        except Exception as e:
            self.notificacion(f"❌ Error al guardar cliente: {str(e)}", tipo="error")

    def crear_tramite_ui(self):
        """Crea el trámite usando los datos del cliente actual"""
        cedula = self.cre_cedula.text().strip()
        nombres = self.cre_nombres.text().strip()
        apellidos = self.cre_apellidos.text().strip()
        tipo = self.tramite_tipo.currentText()

        # Validar que existan datos del cliente
        if not all([cedula, nombres, apellidos]):
            self.notificacion("❌ Primero guarde los datos del cliente", tipo="error")
            return

        if len(cedula) != 10:
            self.notificacion("❌ Cédula inválida", tipo="error")
            return

        # Crear el trámite
        try:
            res = crearTramite(cedula, nombres, apellidos, tipo, self.config["base_path"])
            if not res.get("ok"):
                self.notificacion(f"❌ Error al crear trámite: {res.get('error', '')}", tipo="error")
                return

            # Guardar referencias
            self._tramite_path = res["path"]
            self._tramite_cedula = cedula
            self._tramite_tipo = tipo

            self.notificacion(f"✅ Trámite creado exitosamente", tipo="success")

            # Ir al formulario dinámico
            self.build_dynamic_form(tipo)
            self.stacked.setCurrentIndex(3)

        except Exception as e:
            self.notificacion(f"❌ Error: {str(e)}", tipo="error")

    # ---------------------
    # PANEL: Listar trámites
    # ---------------------
    def panel_listar(self):
        panel = QWidget()
        layout = QVBoxLayout()

        btn = QPushButton("Listar trámites")
        btn.clicked.connect(self.listar_tramites)
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(["Archivo", "Cédula", "Fecha", "Ruta"])

        layout.addWidget(btn)
        layout.addWidget(self.table)
        panel.setLayout(layout)
        self.stacked.addWidget(panel)

    def listar_tramites(self):
        base = self.config.get("base_path", "data/tramites")
        items = listarTramites(base)

        self.table.setRowCount(len(items))
        for row, it in enumerate(items):
            self.table.setItem(row, 0, QTableWidgetItem(it.get("archivo", "")))
            self.table.setItem(row, 1, QTableWidgetItem(it.get("cedula", "")))
            self.table.setItem(row, 2, QTableWidgetItem(it.get("fecha", "")))
            self.table.setItem(row, 3, QTableWidgetItem(it.get("ruta", "")))

    # ---------------------
    # PANEL: Formulario dinámico
    # ---------------------
    def panel_formulario(self):
        """Panel para llenar el formulario dinámico del trámite"""
        self.form_panel = QWidget()
        layout = QVBoxLayout(self.form_panel)

        # Título
        titulo = QLabel("Formulario del Trámite")
        titulo.setStyleSheet("font-weight: bold; font-size: 14px; color: #2B7BE4;")
        layout.addWidget(titulo)

        # Crear contenedor para los campos
        self.form_fields_container = QWidget()
        self.form_layout = QFormLayout(self.form_fields_container)  # Inicialización de form_layout
        self.form_layout.setLabelAlignment(Qt.AlignRight)
        self.form_layout.setHorizontalSpacing(16)
        self.form_layout.setVerticalSpacing(10)
        
        layout.addWidget(self.form_fields_container)

        # Botones
        btn_layout = QHBoxLayout()
        self.btn_volver_form = QPushButton("⬅️ Volver")
        self.btn_volver_form.setFixedHeight(30)
        self.btn_volver_form.clicked.connect(lambda: self.stacked.setCurrentIndex(1))

        self.btn_confirmar_form = QPushButton("✅ Confirmar")
        self.btn_confirmar_form.setFixedHeight(30)
        self.btn_confirmar_form.clicked.connect(self.confirmar_formulario_ui)

        btn_layout.addWidget(self.btn_volver_form)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_confirmar_form)
        layout.addLayout(btn_layout)

        self.stacked.addWidget(self.form_panel)

    def build_dynamic_form(self, tramite_tipo):
        """Construye dinámicamente el formulario según el tipo de trámite"""
        # Limpiar el formulario previo
        while self.form_layout.count():
            item = self.form_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # Campos del formulario según el tipo de trámite
        self.form_fields = {}
        campos = FORM_MODELS.get(tramite_tipo, [])

        for campo in campos:
            label_text = campo[0]
            tipo_campo = campo[1] if len(campo) > 1 else "text"
            opciones = campo[2] if len(campo) > 2 else []

            # Crear widgets según tipo
            if tipo_campo == "date":
                widget = QDateEdit()
                widget.setCalendarPopup(True)
                widget.setDisplayFormat("dd/MM/yyyy")
                widget.setDate(QDate.currentDate())
            elif tipo_campo == "combo":
                widget = QComboBox()
                widget.addItems(opciones)
            elif tipo_campo == "multiline":
                widget = QTextEdit()
                widget.setFixedHeight(80)
            else:  # texto por defecto
                widget = QLineEdit()
                widget.setPlaceholderText(label_text)

            self.form_layout.addRow(label_text, widget)
            self.form_fields[label_text] = widget

    def recoger_datos_formulario(self):
        """Recopila los datos del formulario dinámico"""
        datos = {}
        for label, widget in self.form_fields.items():
            if isinstance(widget, QDateEdit):
                datos[label] = widget.date().toString("yyyy-MM-dd")
            elif isinstance(widget, QTextEdit):
                datos[label] = widget.toPlainText()
            elif isinstance(widget, QComboBox):
                datos[label] = widget.currentText()
            else:  # QLineEdit
                datos[label] = widget.text().strip()
        return datos

    def confirmar_formulario_ui(self):
        """Confirma el trámite guardando los datos del formulario"""
        if not hasattr(self, "_tramite_path") or not self._tramite_path:
            self.notificacion("❌ No hay un trámite en edición", tipo="error")
            return

        try:
            # Recoger datos del formulario
            datos_especificos = self.recoger_datos_formulario()

            # Validar que al menos haya un campo completado
            if not any(v for v in datos_especificos.values()):
                self.notificacion("❌ Complete al menos un campo del formulario", tipo="error")
                return

            # Guardar datos en el JSON del trámite
            with open(self._tramite_path, "r+", encoding="utf-8") as f:
                tramite_data = json.load(f)
                tramite_data["datos_especificos"] = datos_especificos
                f.seek(0)
                json.dump(tramite_data, f, ensure_ascii=False, indent=2)
                f.truncate()

            # Confirmar el trámite en el core
            res = confirmarTramite(
                self._tramite_cedula,
                self._tramite_tipo,
                self.config["base_path"]
            )

            if res.get("ok"):
                self.notificacion(f"✅ Trámite confirmado correctamente", tipo="success")
                # Volver al panel de crear trámite
                self.stacked.setCurrentIndex(1)
                # Limpiar referencias
                if hasattr(self, "_tramite_path"):
                    del self._tramite_path
            else:
                raise Exception(res.get("error", "Error desconocido"))

        except Exception as e:
            self.notificacion(f"❌ Error al confirmar: {str(e)}", tipo="error")

    def abrir_config(self):
        """Abre el diálogo de configuración"""
        dialog = config_dialog(self)
        dialog.exec_()  # Esto abre el diálogo como modal

    def cambiar_panel(self, index):
        self.stacked.setCurrentIndex(index)

    def guardar_config(self):
        """Guarda la configuración actual en un archivo JSON"""
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(self.config, f, ensure_ascii=False, indent=2)
