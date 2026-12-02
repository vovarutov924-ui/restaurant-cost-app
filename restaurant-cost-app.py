import sys
import requests
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QTableWidget, QTableWidgetItem,
    QTabWidget, QTextEdit, QMessageBox, QStyledItemDelegate, QFormLayout,
    QDialogButtonBox, QMainWindow, QComboBox, QDialog, QHeaderView, QFrame
)
from PySide6.QtGui import QDoubleValidator, QAction, QActionGroup, QFont
from PySide6.QtCore import Qt
import sqlite3

# --- СТИЛИ (CSS для приложения) ---
STYLE_SHEET = """
QWidget {
    font-family: 'Segoe UI', Arial, sans-serif;
    font-size: 14px;
    background-color: #1e1e1e;
    color: #e0e0e0;
}
QMainWindow {
    background-color: #1e1e1e;
}
QTabWidget::pane {
    border: 1px solid #333;
    background: #2d2d2d;
    border-radius: 5px;
}
QTabBar::tab {
    background: #252526;
    color: #ccc;
    padding: 8px 20px;
    border-top-left-radius: 5px;
    border-top-right-radius: 5px;
}
QTabBar::tab:selected {
    background: #2d2d2d;
    color: white;
    border-bottom: 2px solid #007acc;
}
QLineEdit, QComboBox {
    background-color: #3c3c3c;
    border: 1px solid #555;
    border-radius: 4px;
    padding: 5px;
    color: white;
}
QLineEdit:focus, QComboBox:focus {
    border: 1px solid #007acc;
}
QPushButton {
    background-color: #0e639c;
    color: white;
    border: none;
    border-radius: 4px;
    padding: 8px 15px;
    font-weight: bold;
}
QPushButton:hover {
    background-color: #1177bb;
}
QPushButton:pressed {
    background-color: #094771;
}
QPushButton#btn_add {
    background-color: #2e7d32;
}
QPushButton#btn_add:hover {
    background-color: #388e3c;
}
QPushButton#btn_calc {
    background-color: #c62828;
}
QPushButton#btn_calc:hover {
    background-color: #d32f2f;
}
QTableWidget {
    background-color: #2d2d2d;
    alternate-background-color: #333333;
    gridline-color: #444;
    border: 1px solid #444;
    border-radius: 4px;
}
QHeaderView::section {
    background-color: #252526;
    color: #ccc;
    padding: 5px;
    border: 1px solid #444;
}
QTextEdit {
    background-color: #2d2d2d;
    border: 1px solid #444;
    border-radius: 4px;
    color: #e0e0e0;
}
QLabel {
    font-weight: bold;
    color: #cccccc;
}
QLabel#result_label {
    font-size: 18px;
    color: #4caf50;
}
"""

class IngredientDelegate(QStyledItemDelegate):
    def createEditor(self, parent, option, index):
        if index.column() == 1 or index.column() == 2:
            editor = QLineEdit(parent)
            validator = QDoubleValidator(0.0, 99999.0, 2)
            editor.setValidator(validator)
            return editor
        return super().createEditor(parent, option, index)

    def displayText(self, value, locale):
        if isinstance(value, float):
            return f"{value:.2f}"
        return super().displayText(value, locale)


class RestaurantSelector(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Вход в систему")
        self.setFixedSize(350, 150)
        self.setStyleSheet(STYLE_SHEET)

        layout = QVBoxLayout()
        
        title = QLabel("Выберите ресторан")
        title.setStyleSheet("font-size: 18px; color: #007acc; margin-bottom: 10px;")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

        self.comboBox = QComboBox()
        self.load_restaurants()
        layout.addWidget(self.comboBox)

        button_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        button_box.accepted.connect(self.accept)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)

        self.setLayout(layout)

    def load_restaurants(self):
        conn = sqlite3.connect('costchef.db')
        c = conn.cursor()
        c.execute('SELECT name FROM restaurants ORDER BY id ASC')
        restaurants = [row[0] for row in c.fetchall()]
        conn.close()
        self.comboBox.addItems(restaurants)


class CostApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("CostChef - Умный калькулятор себестоимости")
        self.resize(1000, 750)
        self.setStyleSheet(STYLE_SHEET)

        # ИСПРАВЛЕНО: добавили создание comboBox
        self.comboBox = QComboBox()
        self.current_restaurant_id = 1

        self.init_db()

        # Центральный виджет с вкладками
        self.tabs = QTabWidget()
        self.tab_ingredients = QWidget()
        self.tab_ai = QWidget()

        self.tabs.addTab(self.tab_ingredients, "📦 Ингредиенты")
        self.tabs.addTab(self.tab_ai, "🤖 Анализ ИИ")

        self.init_ingredients_tab()
        self.init_ai_tab()

        self.setCentralWidget(self.tabs)

    def init_db(self):
        conn = sqlite3.connect('costchef.db')
        c = conn.cursor()

        c.execute('''CREATE TABLE IF NOT EXISTS restaurants (
                id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE)''')
        
        c.execute('''CREATE TABLE IF NOT EXISTS ingredients (
                id INTEGER PRIMARY KEY AUTOINCREMENT, restaurant_id INTEGER NOT NULL,
                category TEXT NOT NULL, name TEXT NOT NULL, price REAL NOT NULL, 
                grams REAL NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(restaurant_id) REFERENCES restaurants(id))''')

        c.execute('INSERT OR IGNORE INTO restaurants (name) VALUES (?)', ('Основной ресторан',))
        conn.commit()
        conn.close()

    def init_ingredients_tab(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        # Блок добавления
        input_frame = QFrame()
        input_frame.setStyleSheet("background-color: #252526; border-radius: 8px;")
        input_layout = QVBoxLayout(input_frame)
        
        title_input = QLabel("Добавить новый ингредиент")
        title_input.setStyleSheet("font-size: 16px; color: #007acc;")
        input_layout.addWidget(title_input)

        form_layout = QFormLayout()
        self.category_input = QComboBox()
        self.category_input.addItems(["Кухня", "Бар", "Хоз товары"])
        
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Например: Сыр Пармезан")
        
        self.price_input = QLineEdit()
        self.price_input.setPlaceholderText("Цена за 1 кг (руб)")
        self.price_input.setValidator(QDoubleValidator(0.0, 99999.0, 2))
        
        self.grams_input = QLineEdit()
        self.grams_input.setPlaceholderText("Вес порции (г)")
        self.grams_input.setValidator(QDoubleValidator(0.0, 99999.0, 2))

        form_layout.addRow("Категория:", self.category_input)
        form_layout.addRow("Название:", self.name_input)
        form_layout.addRow("Цена за кг:", self.price_input)
        form_layout.addRow("Граммы:", self.grams_input)

        input_layout.addLayout(form_layout)

        self.add_btn = QPushButton("➕ Добавить ингредиент")
        self.add_btn.setObjectName("btn_add")
        self.add_btn.setFixedHeight(40)
        self.add_btn.clicked.connect(self.add_ingredient)
        input_layout.addWidget(self.add_btn)

        layout.addWidget(input_frame)

        # Блок таблицы и поиска
        search_layout = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("🔍 Поиск по названию...")
        self.search_input.textChanged.connect(self.load_ingredients)
        search_layout.addWidget(self.search_input)
        
        refresh_btn = QPushButton("Обновить")
        refresh_btn.setFixedWidth(100)
        refresh_btn.clicked.connect(self.load_ingredients)
        search_layout.addWidget(refresh_btn)
        
        layout.addLayout(search_layout)

        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels(["Название", "Цена/кг", "Граммы", "Стоимость", "Категория", "Создан", "Изменен"])
        self.table.setItemDelegate(IngredientDelegate(self))
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # Блок расчета
        calc_frame = QFrame()
        calc_frame.setStyleSheet("background-color: #252526; border-radius: 8px;")
        calc_layout = QHBoxLayout(calc_frame)
        
        calc_layout.addWidget(QLabel("Наценка (%):"))
        self.markup_input = QLineEdit("200")
        self.markup_input.setFixedWidth(80)
        self.markup_input.setValidator(QDoubleValidator(0.0, 99999.0, 2))
        calc_layout.addWidget(self.markup_input)

        self.calc_btn = QPushButton("Рассчитать себестоимость")
        self.calc_btn.setObjectName("btn_calc")
        self.calc_btn.setFixedHeight(40)
        self.calc_btn.clicked.connect(self.calculate)
        calc_layout.addWidget(self.calc_btn)

        self.result_label = QLabel("Себестоимость: —")
        self.result_label.setObjectName("result_label")
        calc_layout.addWidget(self.result_label)

        layout.addWidget(calc_frame)
        self.tab_ingredients.setLayout(layout)

    def init_ai_tab(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(20, 20, 20, 20)

        title = QLabel("Анализ блюда нейросетью CostChef")
        title.setStyleSheet("font-size: 18px; color: #007acc; margin-bottom: 10px;")
        layout.addWidget(title)

        self.ai_output = QTextEdit()
        self.ai_output.setReadOnly(True)
        self.ai_output.setStyleSheet("font-family: 'Consolas', monospace; font-size: 14px; padding: 10px;")
        layout.addWidget(self.ai_output)

        self.ask_btn = QPushButton("🧠 Спросить ИИ")
        self.ask_btn.setFixedHeight(45)
        self.ask_btn.clicked.connect(self.ask_ai)
        layout.addWidget(self.ask_btn)

        self.tab_ai.setLayout(layout)

    def add_ingredient(self):
        category = self.category_input.currentText()
        name = self.name_input.text().strip()
        price_text = self.price_input.text().strip()
        grams_text = self.grams_input.text().strip()

        if not name or not price_text or not grams_text:
            QMessageBox.warning(self, "Ошибка", "Заполните все поля.")
            return

        try:
            price = float(price_text)
            grams = float(grams_text)
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Введите числа в поля цены и граммов")
            return

        conn = sqlite3.connect('costchef.db')
        c = conn.cursor()
        c.execute('INSERT INTO ingredients (restaurant_id, category, name, price, grams) VALUES (?, ?, ?, ?, ?)',
                  (self.current_restaurant_id, category, name, price, grams))
        conn.commit()
        conn.close()

        self.load_ingredients()
        self.name_input.clear()
        self.price_input.clear()
        self.grams_input.clear()

    def calculate(self):
        total = 0
        for row in range(self.table.rowCount()):
            try:
                cost_item = self.table.item(row, 3)
                if cost_item is not None:
                    total += float(cost_item.text())
            except ValueError:
                pass

        try:
            markup = float(self.markup_input.text())
        except ValueError:
            QMessageBox.warning(self, "Ошибка", "Введите корректную наценку")
            return

        price = total * (1 + markup / 100)
        self.result_label.setText(f"Себестоимость: {total:.2f} ₽  |  Цена продажи: {price:.2f} ₽")

    def ask_ai(self):
        ingredients = []
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            cost_item = self.table.item(row, 3)
            if name_item and cost_item:
                ingredients.append(f"{name_item.text()}: {cost_item.text()} ₽")

        total_label = self.result_label.text()

        if not total_label.startswith("Себестоимость:") or total_label == "Себестоимость: —":
            QMessageBox.warning(self, "Ошибка", "Сначала рассчитайте себестоимость блюда.")
            return

        prompt = (f"У меня есть блюдо. Ингредиенты: {', '.join(ingredients)}. "
                  f"{total_label}. Проанализируй и скажи: стоит ли поднять цену, заменить ингредиент или убрать его? "
                  "Ответь структурированно, используя таблицы.")

        self.ask_btn.setText("Думает...")
        self.ask_btn.setEnabled(False)
        QApplication.processEvents()

        url = "http://127.0.0.1:1234/v1/chat/completions"
        data = {
            "model": "local-model",
            "messages": [
                {"role": "system", "content": "Ты — опытный шеф-повар. Отвечай кратко и по делу."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": 800
        }

        try:
            response = requests.post(url, headers={"Content-Type": "application/json"}, json=data, timeout=120)
            if response.status_code == 200:
                self.ai_output.setText(response.json()["choices"][0]["message"]["content"])
            else:
                self.ai_output.setText(f"Ошибка LM Studio: {response.status_code}")
        except requests.exceptions.ConnectionError:
            self.ai_output.setText("❌ Нет подключения к LM Studio.\nУбедитесь, что запущен сервер на порту 1234.")
        except Exception as e:
            self.ai_output.setText(f"❌ Ошибка: {e}")
        finally:
            self.ask_btn.setText("🧠 Спросить ИИ")
            self.ask_btn.setEnabled(True)

    def load_ingredients(self):
        conn = sqlite3.connect('costchef.db')
        c = conn.cursor()
        search_text = self.search_input.text().strip()
        
        query = '''SELECT name, price, grams, (price / 1000) * grams, category, created_at, updated_at
                   FROM ingredients WHERE restaurant_id = ?'''
        params = [self.current_restaurant_id]
        
        if search_text:
            query += " AND name LIKE ?"
            params.append(f'%{search_text}%')
        
        query += " ORDER BY id DESC"
        c.execute(query, params)
        rows = c.fetchall()
        conn.close()

        self.table.setRowCount(0)
        for row in rows:
            name, price, grams, cost, category, created_at, updated_at = row
            
            created_str = created_at.split(".")[0] if isinstance(created_at, str) else created_at.strftime("%d.%m.%Y")
            updated_str = updated_at.split(".")[0] if isinstance(updated_at, str) else updated_at.strftime("%d.%m.%Y")

            self.table.insertRow(self.table.rowCount())
            
            items = [
                QTableWidgetItem(name), QTableWidgetItem(f"{price:.2f}"),
                QTableWidgetItem(f"{grams:.2f}"), QTableWidgetItem(f"{cost:.2f}"),
                QTableWidgetItem(category), QTableWidgetItem(created_str),
                QTableWidgetItem(updated_str)
            ]
            
            for col, item in enumerate(items):
                if col in [1, 2, 3]: item.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                else: item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)
                self.table.setItem(self.table.rowCount() - 1, col, item)

    def show_login_window(self):
        selector = RestaurantSelector(self)
        if selector.exec() == QDialog.Accepted:
            # ИСПРАВЛЕНО: теперь self.comboBox существует
            self.comboBox.setCurrentText(selector.comboBox.currentText())
            
            conn = sqlite3.connect('costchef.db')
            c = conn.cursor()
            c.execute('SELECT id FROM restaurants WHERE name = ?', (selector.comboBox.currentText(),))
            row = c.fetchone()
            conn.close()
            
            if row: 
                self.current_restaurant_id = row[0]
            
            self.load_ingredients()
            self.show()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = CostApp()
    window.show_login_window()
    sys.exit(app.exec())