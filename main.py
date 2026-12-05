import sys
import sqlite3
from datetime import datetime
import serial
import serial.tools.list_ports
from PyQt6.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QHeaderView, QRadioButton
from PyQt6.QtCore import QTimer, QThread, pyqtSignal
import khasan


class ArduinoSerial(QThread):
    message_received = pyqtSignal(str)

    def __init__(self, port="COM8", baudrate=9600):
        super().__init__()
        self.port = port
        self.baudrate = baudrate
        self.ser = None
        self.running = False

    @staticmethod
    def find_arduino_port():
        ports = serial.tools.list_ports.comports()
        for p in ports:
            if "Arduino" in p.description or "CH340" in p.description or "USB" in p.description:
                return p.device
        return ports[0].device if ports else None

    def connect_port(self):
        target_port = self.port or self.find_arduino_port()
        if not target_port:
            return False
        try:
            self.ser = serial.Serial(target_port, self.baudrate, timeout=0.5)
            self.running = True
            return True
        except Exception:
            return False

    def send_command(self, cmd: str):
        if self.ser and self.ser.is_open:
            try:
                self.ser.write((cmd + "\n").encode("utf-8"))
            except Exception:
                pass

    def run(self):
        if not self.connect_port():
            return
        while self.running:
            try:
                if self.ser and self.ser.in_waiting > 0:
                    line = self.ser.readline().decode("utf-8", errors="ignore").strip()
                    if line:
                        self.message_received.emit(line)
            except Exception:
                self.running = False
                break

    def stop(self):
        self.running = False
        if self.ser and self.ser.is_open:
            self.ser.close()
        self.wait()


class MyForm(QMainWindow, khasan.Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.statusbar.hide()
        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.is_auto = True

        self.radioButton.setText("Машина въезжает")
        self.radioButton_exit = QRadioButton("Машина выезжает")
        self.horizontalLayout.insertWidget(1, self.radioButton_exit)

        self.radioButton.clicked.connect(self.manual_enter)
        self.radioButton_exit.clicked.connect(self.manual_exit)

        self.conn = sqlite3.connect("parking.db")
        self.cur = self.conn.cursor()
        self.init_db()

        self.pushButton_3.clicked.connect(self.show_spots)
        self.pushButton_4.clicked.connect(self.show_logs)
        self.pushButton_6.clicked.connect(self.enable_auto)
        self.pushButton_7.clicked.connect(self.enable_mn)
        self.pushButton.clicked.connect(self.deny_entry)

        self.arduino = ArduinoSerial(port="COM8", baudrate=9600)
        self.arduino.message_received.connect(self.handle_arduino_data)
        self.arduino.start()

        self.set_mode(True)
        self.show_logs()

    def init_db(self):
        self.cur.execute("CREATE TABLE IF NOT EXISTS spots (id INTEGER PRIMARY KEY, num TEXT, busy INTEGER)")
        self.cur.execute(
            "CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT, spot_id INTEGER, event TEXT, FOREIGN KEY(spot_id) REFERENCES spots(id))"
        )
        self.cur.execute("SELECT COUNT(*) FROM spots")
        if self.cur.fetchone()[0] == 0:
            for i in range(1, 11):
                self.cur.execute("INSERT INTO spots VALUES (?, ?, ?)", (i, f"Место №{i}", 0))
        self.conn.commit()

    def handle_arduino_data(self, message):
        if not self.is_auto:
            return

        if message == "BTN_IN":
            self.process_enter(auto_close=True)
        elif message == "BTN_OUT":
            self.process_exit(auto_close=True)

    def enable_auto(self):
        self.set_mode(True)

    def enable_mn(self):
        self.set_mode(False)

    def update_ui(self):
        self.cur.execute("SELECT COUNT(*) FROM spots WHERE busy = 0")
        free = self.cur.fetchone()[0]
        self.label.setText(f"Свободных мест: {free} из 10")
        self.label_2.setText("Вход: Разрешен" if free > 0 else "Вход: Запрещен")

        if free == 0:
            self.radioButton.setEnabled(False)
            self.radioButton.setText("Машина въезжает (Мест нет)")
            self.radioButton.setAutoExclusive(False)
            self.radioButton.setChecked(False)
            self.radioButton.setAutoExclusive(True)
        else:
            self.radioButton.setText("Машина въезжает")
            self.radioButton.setEnabled(not self.is_auto)

    def manual_enter(self):
        self.process_enter(auto_close=False)

    def manual_exit(self):
        self.process_exit(auto_close=False)

    def process_enter(self, auto_close=False):
        self.cur.execute("SELECT id FROM spots WHERE busy = 0 LIMIT 1")
        spot = self.cur.fetchone()
        if spot:
            self.cur.execute("UPDATE spots SET busy = 1 WHERE id = ?", (spot[0],))
            self.cur.execute(
                "INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                (datetime.now().strftime("%H:%M:%S"), spot[0], "Въезд разрешен"),
            )
            self.conn.commit()
            self.label_3.setText("Шлагбаум: Открыт (Въезд)")
            self.arduino.send_command("OPEN")
            self.update_ui()
            self.show_logs()

            if auto_close:
                QTimer.singleShot(3000, self.auto_close_barrier)
        else:
            self.label_3.setText("Шлагбаум: Закрыт (Мест нет)")
            self.arduino.send_command("CLOSE")
            self.cur.execute(
                "INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                (datetime.now().strftime("%H:%M:%S"), 1, "Въезд запрещен (мест нет)"),
            )
            self.conn.commit()
            self.update_ui()
            self.show_logs()

    def process_exit(self, auto_close=False):
        self.cur.execute("SELECT id FROM spots WHERE busy = 1 LIMIT 1")
        spot = self.cur.fetchone()
        if spot:
            self.cur.execute("UPDATE spots SET busy = 0 WHERE id = ?", (spot[0],))
            self.cur.execute(
                "INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                (datetime.now().strftime("%H:%M:%S"), spot[0], "Выезд"),
            )
            self.conn.commit()
            self.label_3.setText("Шлагбаум: Открыт (Выезд)")
            self.arduino.send_command("OPEN")
            self.update_ui()
            self.show_logs()

            if auto_close:
                QTimer.singleShot(3000, self.auto_close_barrier)
        else:
            self.label_3.setText("Шлагбаум: Закрыт (Парковка пуста)")
            self.arduino.send_command("CLOSE")

    def auto_close_barrier(self):
        if self.is_auto:
            self.label_3.setText("Шлагбаум: Закрыт")
            self.arduino.send_command("CLOSE")

    def deny_entry(self):
        for rb in (self.radioButton, self.radioButton_exit):
            rb.setAutoExclusive(False)
            rb.setChecked(False)
            rb.setAutoExclusive(True)

        self.label_3.setText("Шлагбаум: Закрыт")
        self.arduino.send_command("CLOSE")
        self.cur.execute(
            "INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
            (datetime.now().strftime("%H:%M:%S"), 1, "Шлагбаум закрыт вручную"),
        )
        self.conn.commit()
        self.show_logs()

    def show_spots(self):
        self.cur.execute("SELECT num, busy FROM spots")
        rows = self.cur.fetchall()
        self.tableWidget.setColumnCount(2)
        self.tableWidget.setHorizontalHeaderLabels(["Место", "Статус"])
        self.tableWidget.setRowCount(len(rows))
        for r, (n, b) in enumerate(rows):
            self.tableWidget.setItem(r, 0, QTableWidgetItem(n))
            self.tableWidget.setItem(r, 1, QTableWidgetItem("Занято" if b else "Свободно"))

    def show_logs(self):
        self.cur.execute(
            "SELECT logs.time, spots.num, logs.event FROM logs JOIN spots ON logs.spot_id = spots.id ORDER BY logs.id DESC"
        )
        rows = self.cur.fetchall()
        self.tableWidget.setColumnCount(3)
        self.tableWidget.setHorizontalHeaderLabels(["Время", "Место", "Событие"])
        self.tableWidget.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, val in enumerate(row):
                self.tableWidget.setItem(r, c, QTableWidgetItem(str(val)))

    def set_mode(self, auto):
        self.is_auto = auto
        self.radioButton_exit.setEnabled(not auto)
        self.pushButton.setEnabled(not auto)
        self.update_ui()

    def closeEvent(self, event):
        self.arduino.stop()
        self.conn.close()
        event.accept()


app = QApplication(sys.argv)
win = MyForm()
win.show()
sys.exit(app.exec())
