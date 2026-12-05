import sys, random, sqlite3
from datetime import datetime
from PyQt6.QtWidgets import QApplication, QMainWindow, QTableWidgetItem, QHeaderView, QRadioButton
import khasan


class MyForm(QMainWindow, khasan.Ui_MainWindow):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.tableWidget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.is_auto = True

        self.radioButton.setText("Машина въезжает")
        self.radioButton_exit = QRadioButton("Машина выезжает")
        self.horizontalLayout.insertWidget(1, self.radioButton_exit)

        self.radioButton.clicked.connect(self.car_enter)
        self.radioButton_exit.clicked.connect(self.car_exit)

        self.conn = sqlite3.connect("parking.db")
        self.cur = self.conn.cursor()
        self.init_db()
        self.fill_random()

        self.pushButton_3.clicked.connect(self.show_spots)
        self.pushButton_4.clicked.connect(self.show_logs)
        self.pushButton_6.clicked.connect(self.enable_auto)
        self.pushButton_7.clicked.connect(self.enable_mn)
        self.pushButton.clicked.connect(self.deny_entry)

        self.set_mode(True)
        self.show_logs()

    def enable_auto(self):
        self.set_mode(True)

    def enable_mn(self):
        self.set_mode(False)

    def init_db(self):
        self.cur.execute("CREATE TABLE IF NOT EXISTS spots (id INTEGER PRIMARY KEY, num TEXT, busy INTEGER)")
        self.cur.execute(
            "CREATE TABLE IF NOT EXISTS logs (id INTEGER PRIMARY KEY AUTOINCREMENT, time TEXT, spot_id INTEGER, event TEXT, FOREIGN KEY(spot_id) REFERENCES spots(id))")
        self.conn.commit()

    def fill_random(self):
        self.cur.execute("DELETE FROM logs")
        self.cur.execute("DELETE FROM spots")
        for i in range(1, 11):
            self.cur.execute("INSERT INTO spots VALUES (?, ?, ?)", (i, f"Место №{i}", random.randint(0, 1)))
        for _ in range(10):
            self.cur.execute("INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                             (datetime.now().strftime("%H:%M:%S"), random.randint(1, 10),
                              random.choice(["Въезд", "Выезд", "Отказ"])))
        self.conn.commit()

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

    def car_enter(self):
        self.cur.execute("SELECT id FROM spots WHERE busy = 0 LIMIT 1")
        spot = self.cur.fetchone()
        if spot:
            self.cur.execute("UPDATE spots SET busy = 1 WHERE id = ?", (spot[0],))
            self.cur.execute("INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                             (datetime.now().strftime("%H:%M:%S"), spot[0], "Въезд разрешен"))
            self.conn.commit()
            self.label_3.setText("Шлагбаум: Открыт (Въезд)")
            self.update_ui()
            self.show_logs()
        else:
            self.label_3.setText("Шлагбаум: Закрыт (Мест нет)")
            self.update_ui()

    def car_exit(self):
        self.cur.execute("SELECT id FROM spots WHERE busy = 1 LIMIT 1")
        spot = self.cur.fetchone()
        if spot:
            self.cur.execute("UPDATE spots SET busy = 0 WHERE id = ?", (spot[0],))
            self.cur.execute("INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                             (datetime.now().strftime("%H:%M:%S"), spot[0], "Выезд"))
            self.conn.commit()
            self.label_3.setText("Шлагбаум: Открыт (Выезд)")
            self.update_ui()
            self.show_logs()
        else:
            self.label_3.setText("Шлагбаум: Закрыт (Парковка пуста)")

    def deny_entry(self):
        for rb in (self.radioButton, self.radioButton_exit):
            rb.setAutoExclusive(False)
            rb.setChecked(False)
            rb.setAutoExclusive(True)

        self.label_3.setText("Шлагбаум: Закрыт")
        self.cur.execute("INSERT INTO logs (time, spot_id, event) VALUES (?, ?, ?)",
                         (datetime.now().strftime("%H:%M:%S"), random.randint(1, 10), "Въезд запрещен"))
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
            "SELECT logs.time, spots.num, logs.event FROM logs JOIN spots ON logs.spot_id = spots.id ORDER BY logs.id DESC")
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


app = QApplication(sys.argv)
win = MyForm()
win.show()
sys.exit(app.exec())
