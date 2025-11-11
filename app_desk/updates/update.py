import requests
import zipfile
import json
import pathlib
import os
from PyQt5.QtCore import QThread, pyqtSignal

VERSION_FILE = pathlib.Path(__file__).parent.parent / "data" / "version.json"

class UpdateThread(QThread):
    update_signal = pyqtSignal(str)

    def __init__(self, version_file):
        super().__init__()
        self.version_file = version_file

    def run(self):
        """Ejecuta en un hilo separado"""
        try:
            if self.version_file.exists():
                self.update_signal.emit("El archivo de versión existe.")
            else:
                self.update_signal.emit("El archivo de versión no existe.")
        except Exception as e:
            self.update_signal.emit(f"Error: {str(e)}")

