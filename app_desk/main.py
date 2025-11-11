import traceback
import sys
from PyQt5.QtWidgets import QApplication
from ui.main_window import VerificadorApp

if __name__ == "__main__":
    try:
        app = QApplication(sys.argv)
        ventana = VerificadorApp()
        ventana.show()
        sys.exit(app.exec_())
    except Exception as e:
        print("Error al iniciar la app:")
        traceback.print_exc()
