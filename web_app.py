import streamlit as st
import sqlite3
import pandas as pd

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
</style>
""", unsafe_allow_html=True)

# База данных
def get_db():
    return sqlite3.connect('costchef.db')

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # ВНИМАНИЕ: Удаляем старые таблицы, чтобы обновить структуру!
    c.execute('DROP TABLE IF EXISTS dishes')
    c.execute('DROP TABLE IF EXISTS ingredients')
    c.execute('DROP TABLE IF EXISTS recipes')
    c.execute('DROP TABLE IF EXISTS restaurants')

    # Таблица ресторанов (пока один, но на будущее)
    c.execute('''CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL)''')
    c.execute('INSERT INTO restaurants (name) VALUES (?)', ('Ресторан Tootsie',))

    # Таблица блюд/полуфабрикатов
    c.execute('''CREATE TABLE IF NOT EXISTS dishes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        station TEXT NOT NULL,
        type TEXT NOT NULL, -- 'Блюдо' или 'Полуфабрикат'
        name TEXT NOT NULL,
        photo_url TEXT)''')
    
    # Таблица справочника ингредиентов (для полуфабрикатов)
    c.execute('''CREATE TABLE IF NOT EXISTS ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        price REAL NOT NULL)''')
    
    # Таблица рецептов (связка блюда и ингредиентов/ПФ)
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

# --- БОКОВАЯ ПАНЕЛЬ (Создание) ---
st.sidebar.title("🏢 Ресторан Tootsie")
st.sidebar.markdown("---")
st.sidebar.header("Создать новую позицию")

with st.sidebar.form("create_dish_form"):
    # 1. Категория
    new_category = st.selectbox("1. Категория", ["Кухня", "Бар", "Хозтовары"])
    
    # 2. Цех (только для Кухни)
    if new_category == "Кухня":
        new_station = st.selectbox("2. Цех", ["Холодный цех", "Горячий цех", "Гриль", "Бургерная", "Пицца", "Суши-бар", "Кондитерская", "Заготовка"])
    else:
        new_station = "Основной"
        
    # 3. Тип
    new_type = st.radio("3. Тип", ["Блюдо", "Полуфабрикат"])
    
    # 4. Название
    new_name = st.text_input("4. Название")
    
    if st.form_submit_button("Создать позицию"):
        if new_name:
            conn = get_db()
            c = conn.cursor()
            c.execute("INSERT INTO dishes (category, station, type, name) VALUES (?, ?, ?, ?)",
                      (new_category, new_station, new_type, new_name))
            conn.commit()
            conn.close()
            st.sidebar.success(f"'{new_name}' создано!")
            st.rerun()
        else:
            st.sidebar.error("Введите название!")

# --- ОСНОВНОЙ ЭКРАН ---
st.title("📋 Технологическая карта")

# Выбор позиции (в верхней части главного экрана)
conn = get_db()
dishes_df = pd.read_sql_query("SELECT id, name, type FROM dishes", conn)
conn.close()

if not dishes_df.empty:
    col_select, col_ttk = st.columns([1, 2])
    
    with col_select:
        st.subheader("Выберите позицию:")
        # Создаем список для выбора
        dish_options = {f"{row['name']} ({row['type']})": row['id'] for _, row in dishes_df.iterrows()}
        selected_label = st.selectbox("", list(dish_options.keys()), label_visibility="collapsed")
        
        if selected_label:
            st.session_state.selected_dish_id = dish_options[selected_label]
    
    with col_ttk:
        if st.session_state.selected_dish_id:
            dish_id = st.session_state.selected_dish_id
            
            # Получаем данные о блюде
            conn = get_db()
            c = conn.cursor()
            c.execute("SELECT name, type FROM dishes WHERE id = ?", (dish_id,))
            dish_data = c.fetchone()
            
            st.subheader(f"{dish_data[0]} ({dish_data[1]})")
            st.info("📸 Здесь будет фото блюда (функция загрузки в разработке)")
            
            # Добавление ингредиента в ТТК
            st.markdown("**Добавить ингредиент (из справочника):**")
            with st.form("add_ingredient_form"):
                # Получаем список всех ингредиентов из справочника
                c.execute("SELECT id, name FROM ingredients")
                ing_list = c.fetchall()
                ing_dict = {row[1]: row[0] for row in ing_list}
                
                if not ing_dict:
                    st.warning("Справочник ингредиентов пуст. Сначала создайте ингредиент в боковой панели (как 'Полуфабрикат').")
                    selected_ing_name = None
                else:
                    selected_ing_name = st.selectbox("Выберите ингредиент", list(ing_dict.keys()))
                
                ing_grams = st.number_input("Вес брутто (г)", min_value=0.0)
                
                if st.form_submit_button("Добавить в рецепт"):
                    if selected_ing_name and ing_grams > 0:
                        ing_id = ing_dict[selected_ing_name]
                        c.execute("INSERT INTO recipes (dish_id, ingredient_id, grams) VALUES (?, ?, ?)", (dish_id, ing_id, ing_grams))
                        conn.commit()
                        st.success(f"'{selected_ing_name}' добавлен в ТТК!")
                        st.rerun()
                    else:
                        st.error("Выберите ингредиент и укажите вес")
            
            # Вывод ТТК
            c.execute('''SELECT i.name, r.grams, i.price, (r.grams / 1000) * i.price 
                         FROM recipes r JOIN ingredients i ON r.ingredient_id = i.id 
                         WHERE r.dish_id = ?''', (dish_id,))
            recipe_rows = c.fetchall()
            
            if recipe_rows:
                df_recipe = pd.DataFrame(recipe_rows, columns=["Ингредиент", "Вес (г)", "Цена/кг", "Стоимость"])
                st.dataframe(df_recipe, use_container_width=True, hide_index=True)
                
                total_cost = df_recipe["Стоимость"].sum()
                st.metric("Себестоимость", f"{total_cost:.2f} ₽")
                
                markup = st.slider("Наценка (%)", 0, 500, 200, 10)
                sell_price = total_cost * (1 + markup / 100)
                st.metric("Цена продажи", f"{sell_price:.2f} ₽")
            else:
                st.info("В ТТК еще нет ингредиентов.")
            
            conn.close()
else:
    st.info("Создайте первую позицию в боковой панели слева.")

# --- СПРАВОЧНИК ИНГРЕДИЕНТОВ (внизу) ---
st.markdown("---")
st.subheader("📚 Справочник ингредиентов (Полуфабрикаты)")
with st.expander("Управление справочником"):
    with st.form("add_ingredient_db_form"):
        new_ing_name = st.text_input("Название ингредиента (например, Сыр Пармезан)")
        new_ing_price = st.number_input("Цена за 1 кг (руб)", min_value=0.0)
        
        if st.form_submit_button("Добавить в справочник"):
            if new_ing_name and new_ing_price > 0:
                conn = get_db()
                c = conn.cursor()
                try:
                    c.execute("INSERT INTO ingredients (name, price) VALUES (?, ?)", (new_ing_name, new_ing_price))
                    conn.commit()
                    st.success(f"'{new_ing_name}' добавлен в справочник!")
                except sqlite3.IntegrityError:
                    st.error(f"Ингредиент '{new_ing_name}' уже существует!")
                finally:
                    conn.close()
                    st.rerun()
    
    # Просмотр справочника
    conn = get_db()
    ing_df = pd.read_sql_query("SELECT name as 'Название', price as 'Цена за кг' FROM ingredients", conn)
    conn.close()
    if not ing_df.empty:
        st.dataframe(ing_df, use_container_width=True, hide_index=True)
    else:
        st.info("Справочник пуст.")