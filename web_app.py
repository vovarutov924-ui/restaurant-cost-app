import streamlit as st
import sqlite3
import pandas as pd
from datetime import datetime

# Настройка страницы
st.set_page_config(page_title="CostChef TTK", page_icon="🍳", layout="wide")

# Стили
st.markdown("""
<style>
    .stApp { background-color: #0e1117; }
    .stButton>button { background-color: #007acc; color: white; border-radius: 8px; font-weight: bold; }
    .stButton>button:hover { background-color: #005a9e; }
    .stTextInput>div>div>input, .stNumberInput>div>div>input { background-color: #262730; color: white; }
    div[data-testid="stMetric"] { background-color: #262730; padding: 15px; border-radius: 10px; border-left: 5px solid #007acc; }
    .ttk-card { background-color: #1e1e1e; padding: 20px; border-radius: 10px; border: 1px solid #333; margin-top: 20px; }
</style>
""", unsafe_allow_html=True)

# База данных
def get_db():
    return sqlite3.connect('costchef.db')

def init_db():
    conn = get_db()
    c = conn.cursor()
    # Таблица блюд/полуфабрикатов
    c.execute('''CREATE TABLE IF NOT EXISTS dishes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        station TEXT NOT NULL,
        type TEXT NOT NULL, -- 'Блюдо' или 'Полуфабрикат'
        name TEXT NOT NULL,
        price REAL DEFAULT 0.0,
        photo_url TEXT)''')
    # Таблица ингредиентов (справочник)
    c.execute('''CREATE TABLE IF NOT EXISTS ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        price REAL NOT NULL)''')
    # Таблица рецептов (связка блюда и ингредиентов)
    c.execute('''CREATE TABLE IF NOT EXISTS recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dish_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        grams REAL NOT NULL,
        FOREIGN KEY(dish_id) REFERENCES dishes(id),
        FOREIGN KEY(ingredient_id) REFERENCES ingredients(id))''')
    conn.commit()
    conn.close()

init_db()

# Инициализация состояния сессии
if 'selected_dish_id' not in st.session_state:
    st.session_state.selected_dish_id = None

st.title("🍳 CostChef - Технологические карты")
st.markdown("---")

# Боковая панель: Создание блюда
st.sidebar.header("Создать новое блюдо/ПФ")
with st.sidebar.form("create_dish_form"):
    new_category = st.selectbox("Категория", ["Кухня", "Бар", "Хозтовары"])
    
    if new_category == "Кухня":
        new_station = st.selectbox("Цех", ["Холодный цех", "Горячий цех", "Гриль", "Бургерная", "Пицца", "Суши-бар", "Кондитерская", "Заготовка"])
    else:
        new_station = "Основной"
        
    new_type = st.radio("Тип", ["Блюдо", "Полуфабрикат"])
    new_name = st.text_input("Название (например, Салат Цезарь)")
    
    if st.form_submit_button("Создать позицию"):
        if new_name:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO dishes (category, station, type, name) VALUES (?, ?, ?, ?)",
                      (new_category, new_station, new_type, new_name))
            conn.commit()
            conn.close()
            st.sidebar.success(f"'{new_name}' создано!")
        else:
            st.sidebar.error("Введите название!")

# Основной экран
col1, col2 = st.columns([1, 2])

with col1:
    st.subheader("🔍 Выбор позиции")
    
    # Фильтры
    filter_cat = st.selectbox("Категория", ["Все", "Кухня", "Бар", "Хозтовары"])
    filter_type = st.radio("Тип", ["Все", "Блюдо", "Полуфабрикат"], horizontal=True)
    search_query = st.text_input("Поиск по названию")
    
    # Загрузка позиций
    conn = get_db()
    query = "SELECT id, name FROM dishes WHERE 1=1"
    params = []
    
    if filter_cat != "Все":
        query += " AND category = ?"
        params.append(filter_cat)
    if filter_type != "Все":
        query += " AND type = ?"
        params.append(filter_type)
    if search_query:
        query += " AND name LIKE ?"
        params.append(f"%{search_query}%")
        
    dishes_df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    
    if not dishes_df.empty:
        # Выбор блюда
        dish_options = dishes_df['name'].tolist()
        selected_name = st.selectbox("Выберите позицию:", dish_options)
        
        # Находим ID выбранного блюда
        selected_row = dishes_df[dishes_df['name'] == selected_name].iloc[0]
        st.session_state.selected_dish_id = int(selected_row['id'])
    else:
        st.info("Нет позиций подходящих под фильтр.")
        st.session_state.selected_dish_id = None

with col2:
    st.subheader("📋 Технологическая карта")
    
    if st.session_state.selected_dish_id:
        dish_id = st.session_state.selected_dish_id
        
        # Получаем данные о блюде
        conn = get_db()
        c = conn.cursor()
        c.execute("SELECT name, photo_url FROM dishes WHERE id = ?", (dish_id,))
        dish_data = c.fetchone()
        
        # Заглушка для фото
        st.markdown(f"### {dish_data[0]}")
        st.info("📸 Здесь будет фото блюда (функция загрузки в разработке)")
        
        # Ввод ингредиентов
        st.markdown("**Добавить ингредиент в ТТК:**")
        with st.form("add_ingredient_form"):
            ing_name = st.text_input("Название ингредиента (например, Сыр)")
            ing_price = st.number_input("Цена за 1 кг (руб)", min_value=0.0)
            ing_grams = st.number_input("Вес брутто (г)", min_value=0.0)
            
            if st.form_submit_button("Добавить в рецепт"):
                if ing_name and ing_price > 0 and ing_grams > 0:
                    # 1. Проверяем, есть ли ингредиент в справочнике
                    c.execute("SELECT id FROM ingredients WHERE name = ?", (ing_name,))
                    ing_row = c.fetchone()
                    if ing_row:
                        ing_id = ing_row[0]
                        # Обновляем цену на актуальную
                        c.execute("UPDATE ingredients SET price = ? WHERE id = ?", (ing_price, ing_id))
                    else:
                        # Создаем новый
                        c.execute("INSERT INTO ingredients (name, price) VALUES (?, ?)", (ing_name, ing_price))
                        ing_id = c.lastrowid
                    
                    # 2. Добавляем в рецепт
                    c.execute("INSERT INTO recipes (dish_id, ingredient_id, grams) VALUES (?, ?, ?)", (dish_id, ing_id, ing_grams))
                    conn.commit()
                    st.success(f"'{ing_name}' добавлен в ТТК!")
                    st.rerun()
                else:
                    st.error("Заполните все поля")
        
        # Вывод ТТК
        c.execute('''SELECT i.name, i.price, r.grams, (i.price / 1000) * r.grams 
                     FROM recipes r JOIN ingredients i ON r.ingredient_id = i.id 
                     WHERE r.dish_id = ?''', (dish_id,))
        recipe_rows = c.fetchall()
        conn.close()
        
        if recipe_rows:
            df_recipe = pd.DataFrame(recipe_rows, columns=["Ингредиент", "Цена/кг", "Вес (г)", "Стоимость"])
            st.dataframe(df_recipe, use_container_width=True, hide_index=True)
            
            total_cost = df_recipe["Стоимость"].sum()
            st.metric("Себестоимость блюда", f"{total_cost:.2f} ₽")
            
            markup = st.slider("Наценка (%)", 0, 500, 200, 10)
            sell_price = total_cost * (1 + markup / 100)
            st.metric("Цена продажи", f"{sell_price:.2f} ₽")
        else:
            st.info("В ТТК еще нет ингредиентов. Добавьте их выше.")
    else:
        st.info("Выберите позицию слева, чтобы увидеть ТТК.")