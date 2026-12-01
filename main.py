
from PyQt6.QtWidgets import QApplication, QMainWindow
import khasan
class MyForm(QMainWindow, khasan.Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
app = QApplication([])
window = MyForm()
window.show()
app.exec()
