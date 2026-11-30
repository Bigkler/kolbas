from PySide6 import QtCore, QtWidgets

STYLE = """
QMainWindow { background-color: #000000; }
QLabel, QTableWidget, QPushButton, QLineEdit, QSpinBox, QHeaderView::section {
    background-color: #000000;
    color: #00FF00;
    font-family: 'Consolas', 'Courier New', monospace;
    font-size: 13px;
    border: 1px solid #00FF00;
}
QPushButton:hover { background-color: #002200; }
QPushButton:pressed { background-color: #004400; }
"""
class Ui_MainWindow:
    def setupUi(self, MainWindow):
        MainWindow.resize(800, 686)
        MainWindow.setWindowTitle("Хасанзянов И.А. - Мониторинг датчиков")
        MainWindow.setStyleSheet(STYLE)
        self.centralwidget = QtWidgets.QWidget(MainWindow)
        MainWindow.setCentralWidget(self.centralwidget)

        def place(widget, x, y, w, h):
            widget.setParent(self.centralwidget)
            widget.setGeometry(QtCore.QRect(x, y, w, h))
            return widget

        def spin(x, y, maximum, value):
            s = place(QtWidgets.QSpinBox(), x, y, 71, 26)
            s.setMaximum(maximum)
            s.setValue(value)
            return s

        self.inputInterval = place(QtWidgets.QLineEdit("1"), 0, 10, 221, 71)
        self.inputInterval.setPlaceholderText("Интервал записи, с")
        self.labelLoad = place(QtWidgets.QLabel("Загрузка устройств: --"), 230, 10, 281, 31)
        self.labelLight = place(QtWidgets.QLabel("Освещенность: --"), 230, 50, 281, 31)
        self.btnStart = place(QtWidgets.QPushButton("Старт"), 520, 80, 81, 26)
        self.btnStop = place(QtWidgets.QPushButton("Стоп"), 520, 110, 81, 26)
        self.btnClear = place(QtWidgets.QPushButton("Очистить"), 520, 140, 81, 26)
        self.btnQuery1 = place(QtWidgets.QPushButton("Запрос 1"), 410, 80, 81, 26)
        self.btnQuery2 = place(QtWidgets.QPushButton("Запрос 2"), 410, 110, 81, 26)
        self.btnQuery3 = place(QtWidgets.QPushButton("Запрос 3"), 410, 140, 81, 26)
        self.tableWidget = place(QtWidgets.QTableWidget(), 15, 120, 381, 311)

        self.labelLevels = place(QtWidgets.QLabel("Уровни света 1/2/3:"), 410, 180, 231, 26)
        self.spinLevel1 = spin(410, 210, 1023, 600)
        self.spinLevel2 = spin(490, 210, 1023, 400)
        self.spinLevel3 = spin(570, 210, 1023, 200)
        self.labelLoadLimit = place(QtWidgets.QLabel("Порог загрузки, %:"), 410, 250, 151, 26)
        self.spinLoadLimit = spin(570, 250, 100, 80)
        self.labelLeds = place(QtWidgets.QLabel("Светодиоды: 0 из 3"), 410, 290, 231, 31)
        self.labelStatus = place(QtWidgets.QLabel("Норма"), 410, 330, 231, 31)
        self.btnAlarms = place(QtWidgets.QPushButton("Аварии"), 410, 370, 231, 26)

        MainWindow.setMenuBar(QtWidgets.QMenuBar(MainWindow))
        MainWindow.setStatusBar(QtWidgets.QStatusBar(MainWindow))
        MainWindow.addToolBar(QtCore.Qt.ToolBarArea.TopToolBarArea, QtWidgets.QToolBar(MainWindow))
