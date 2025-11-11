from PyQt5.QtWidgets import QDialog, QFormLayout, QLineEdit, QPushButton, QHBoxLayout, QFileDialog, QMessageBox
import json

class config_dialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ Configuración")
        self.resize(500, 250)
        self.parent_app = parent

        layout = QFormLayout(self)

        # Campo ruta base
        self.basePath = QLineEdit()
        self.basePath.setText(parent.config.get("base_path", "data/tramites"))
        btnExaminar = QPushButton("Examinar")
        btnExaminar.clicked.connect(self.examinar_carpeta)
        hl = QHBoxLayout()
        hl.addWidget(self.basePath)
        hl.addWidget(btnExaminar)
        layout.addRow("Ruta base:", hl)

        # Campos SISLAFT
        self.sis_user = QLineEdit()
        self.sis_user.setText(parent.config.get("sis_user", ""))
        self.sis_pass = QLineEdit()
        self.sis_pass.setText(parent.config.get("sis_pass", ""))
        self.sis_pass.setEchoMode(QLineEdit.Password)

        layout.addRow("Usuario SISLAFT:", self.sis_user)
        layout.addRow("Contraseña SISLAFT:", self.sis_pass)

        # Botones
        btn_layout = QHBoxLayout()
        btnSave = QPushButton("💾 Guardar")
        btnSave.clicked.connect(self.guardar_config)
        btnCancel = QPushButton("❌ Cancelar")
        btnCancel.clicked.connect(self.reject)
        
        btn_layout.addStretch()
        btn_layout.addWidget(btnSave)
        btn_layout.addWidget(btnCancel)
        layout.addRow(btn_layout)

    def examinar_carpeta(self):
        carpeta = QFileDialog.getExistingDirectory(self, "Seleccionar carpeta base")
        if carpeta:
            self.basePath.setText(carpeta)

    def guardar_config(self):
        """Guarda la configuración en el archivo JSON y en la app"""
        try:
            # Actualizar config en la app
            self.parent_app.config["base_path"] = self.basePath.text().strip()
            self.parent_app.config["sis_user"] = self.sis_user.text().strip()
            self.parent_app.config["sis_pass"] = self.sis_pass.text().strip()

            # Guardar en archivo
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(self.parent_app.config, f, ensure_ascii=False, indent=2)

            QMessageBox.information(self, "Éxito", "✅ Configuración guardada correctamente")
            self.accept()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"❌ No se pudo guardar: {str(e)}")