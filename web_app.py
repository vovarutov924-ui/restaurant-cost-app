import streamlit as st
import sqlite3
import requests
import pandas as pd

# Настройка страницы
st.set_page_config(page_title="CostChef", page_icon="🍳", layout="wide")

# Стили (Modern Dark Theme)
st.markdown("""
<style>
    /* Основной фон */
    .stApp { background-color: #0e1117; }
    
    /* Кнопки */
    .stButton>button {
        background-color: #007acc;
        color: white;
        border-radius: 8px;
        border: none;
        padding: 10px 24px;
        font-weight: bold;
        transition: all 0.3s ease;
    }
    .stButton>button:hover {
        background-color: #005a9e;
        transform: translateY(-2px);
    }
    
    /* Поля ввода */
    .stTextInput>div>div>input, .stNumberInput>div>div>input {
        background-color: #262730;
        color: white;
        border-radius: 5px;
    }
    
    /* Таблица */
    .stDataFrame { background-color: #1e1e1e; }
    
    /* Карточки */
    div[data-testid="stMetric"] {
        background-color: #262730;
        padding: 15px;
        border-radius: 10px;
        border-left: 5px solid #007acc;
    }
</style>
""", unsafe_allow_html=True)

# Подключение к базе
def get_db():
    return sqlite3.connect('costchef.db')

# Инициализация базы
def init_db():
    conn = get_db()
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS restaurants (
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL UNIQUE)''')
    c.execute('''CREATE TABLE IF NOT EXISTS ingredients (
            id INTEGER PRIMARY KEY AUTOINCREMENT, restaurant_id INTEGER NOT NULL,
            category TEXT NOT NULL, name TEXT NOT NULL, price REAL NOT NULL, 
            grams REAL NOT NULL)''')
    c.execute('INSERT OR IGNORE INTO restaurants (name) VALUES (?)', ('Основной ресторан',))
    conn.commit()
    conn.close()

init_db()

# Заголовок
st.title("🍳 CostChef - Умный калькулятор себестоимости")
st.markdown("---")

# Боковая панель
st.sidebar.header("📦 Добавить ингредиент")
with st.sidebar.form("add_form"):
    category = st.selectbox("Категория", ["Кухня", "Бар", "Хоз товары"])
    name = st.text_input("Название (например, Сыр Пармезан)")
    price = st.number_input("Цена за 1 кг (руб)", min_value=0.0, step=0.1)
    grams = st.number_input("Вес порции (г)", min_value=0.0, step=0.1)
    
    submitted = st.form_submit_button("➕ Добавить")
    if submitted and name and price > 0 and grams > 0:
        conn = get_db()
        c = conn.cursor()
        c.execute('INSERT INTO ingredients (restaurant_id, category, name, price, grams) VALUES (?, ?, ?, ?, ?)',
                  (1, category, name, price, grams))
        conn.commit()
        conn.close()
        st.sidebar.success(f"'{name}' добавлен!")

# Основной экран
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("Список ингредиентов")
    
    # Поиск
    search = st.text_input("🔍 Поиск по названию", "")
    
    # Загрузка данных
    conn = get_db()
    query = "SELECT id, name, price, grams, (price / 1000) * grams, category FROM ingredients"
    params = []
    if search:
        query += " WHERE name LIKE ?"
        params.append(f"%{search}%")
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    # Вывод таблицы
    if not df.empty:
        # Разделяем таблицу на два столбца: данные и кнопка удаления
        df_display = df[["name", "price", "grams", "(price / 1000) * grams", "category"]].copy()
        df_display.columns = ["Название", "Цена/кг", "Граммы", "Стоимость", "Категория"]
        st.dataframe(df_display, use_container_width=True, hide_index=True)
        
        # Кнопки удаления (выводим в отдельную колонку)
        with st.expander("🗑 Удалить ингредиент"):
            for index, row in df.iterrows():
                col_a, col_b = st.columns([4, 1])
                with col_a:
                    st.write(f"{row['name']} ({row['grams']} г)")
                with col_b:
                    if st.button("Удалить", key=f"del_{row['id']}"):
                        conn = get_db()
                        c = conn.cursor()
                        c.execute("DELETE FROM ingredients WHERE id = ?", (row['id'],))
                        conn.commit()
                        conn.close()
                        st.rerun()
        
        total = df["(price / 1000) * grams"].sum()
        st.metric("Итоговая себестоимость", f"{total:.2f} ₽")
    else:
        st.info("Пока нет ингредиентов.")

with col2:
    st.subheader("💰 Расчет")
    markup = st.number_input("Наценка (%)", min_value=0, value=200, step=10)
    
    if not df.empty:
        total = df["(price / 1000) * grams"].sum()
        sell_price = total * (1 + markup / 100)
        
        st.metric("Себестоимость", f"{total:.2f} ₽")
        st.metric("Цена продажи", f"{sell_price:.2f} ₽")
        
        st.markdown("---")
        if st.button("🧠 Спросить ИИ", use_container_width=True):
            with st.spinner("Нейросеть думает..."):
                ingredients_list = ", ".join([f"{row['name']}: {row['(price / 1000) * grams']:.2f} ₽" for _, row in df.iterrows()])
                prompt = (f"У меня есть блюдо. Ингредиенты: {ingredients_list}. "
                          f"Себестоимость: {total:.2f} ₽. "
                          "Проанализируй и скажи: стоит ли поднять цену или заменить ингредиент?")
                
                try:
                    response = requests.post(
                        "http://127.0.0.1:1234/v1/chat/completions",
                        json={
                            "model": "local-model",
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": 0.2
                        },
                        timeout=120
                    )
                    if response.status_code == 200:
                        answer = response.json()["choices"][0]["message"]["content"]
                        st.success(answer)
                    else:
                        st.error("LM Studio вернул ошибку.")
                except:
                    st.error("❌ Не удалось подключиться к LM Studio. Запущен ли сервер на порту 1234?")