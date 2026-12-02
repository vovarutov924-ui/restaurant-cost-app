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

# --- БАЗА ДАННЫХ ---
def get_db():
    return sqlite3.connect('costchef.db')

def init_db():
    conn = get_db()
    c = conn.cursor()
    
    # Создаем таблицы, если их нет
    c.execute('''CREATE TABLE IF NOT EXISTS restaurants (
        id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS dishes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        category TEXT NOT NULL,
        station TEXT NOT NULL,
        type TEXT NOT NULL, 
        name TEXT NOT NULL,
        photo_url TEXT)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS ingredients (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL UNIQUE,
        price REAL NOT NULL)''')
    
    c.execute('''CREATE TABLE IF NOT EXISTS recipes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        dish_id INTEGER NOT NULL,
        ingredient_id INTEGER NOT NULL,
        grams REAL NOT NULL,
        FOREIGN KEY(dish_id) REFERENCES dishes(id),
        FOREIGN KEY(ingredient_id) REFERENCES ingredients(id))''')
    
    # Добавляем ресторан, если его нет
    c.execute('INSERT OR IGNORE INTO restaurants (id, name) VALUES (1, ?)', ('Ресторан Tootsie',))
    
    conn.commit()
    conn.close()

init_db()

# Инициализация состояния сессии
if 'selected_dish_id' not in st.session_state:
    st.session_state.selected_dish_id = None
if 'new_category' not in st.session_state:
    st.session_state.new_category = None

# --- БОКОВАЯ ПАНЕЛЬ (Создание и выбор) ---
st.sidebar.title("🏢 Ресторан Tootsie")
st.sidebar.markdown("---")
st.sidebar.header("Управление ТТК")

# ШАГ 1: Категория
with st.sidebar.expander("1. Категория", expanded=True):
    new_category = st.selectbox("Выберите категорию", ["", "Кухня", "Бар", "Хозтовары"], key="cat_select")
    if new_category != "" and new_category != st.session_state.new_category:
        st.session_state.new_category = new_category
        st.session_state.selected_dish_id = None # Сбрасываем выбор
        st.rerun()

# ШАГ 2: Цех (только для Кухни)
if st.session_state.new_category == "Кухня":
    with st.sidebar.expander("2. Цех", expanded=True):
        new_station = st.selectbox("Выберите цех", ["", "Холодный цех", "Горячий цех", "Гриль", "Бургерная", "Пицца", "Суши-бар", "Кондитерская", "Заготовка"], key="station_select")
        if new_station != "":
            st.session_state.new_station = new_station

# ШАГ 3: Тип (появляется только если выбран цех или категория не кухня)
if (st.session_state.new_category == "Кухня" and "new_station" in st.session_state) or (st.session_state.new_category in ["Бар", "Хозтовары"]):
    with st.sidebar.expander("3. Тип", expanded=True):
        new_type = st.radio("Блюдо или Полуфабрикат?", ["Блюдо", "Полуфабрикат"], key="type_select")

# ШАГ 4: Выбор или создание позиции
if ('type_select' in st.session_state) and st.session_state.new_category:
    with st.sidebar.expander("4. Позиция", expanded=True):
        # Получаем список существующих позиций для выбранного типа и категории/цеха
        conn = get_db()
        query = "SELECT id, name FROM dishes WHERE category = ? AND type = ?"
        params = [st.session_state.new_category, st.session_state.type_select]
        
        if st.session_state.new_category == "Кухня":
            query += " AND station = ?"
            params.append(st.session_state.new_station)
            
        existing_df = pd.read_sql_query(query, conn, params=params)
        conn.close()
        
        # Выбор: создать новую или открыть существующую
        action = st.radio("Действие:", ["Создать новую", "Открыть существующую"], horizontal=True)
        
        if action == "Создать новую":
            new_name = st.text_input("Введите название новой позиции")
            if st.button("Создать"):
                if new_name:
                    conn = get_db()
                    c = conn.cursor()
                    final_station = st.session_state.get('new_station', 'Основной')
                    c.execute("INSERT INTO dishes (category, station, type, name) VALUES (?, ?, ?, ?)",
                              (st.session_state.new_category, final_station, st.session_state.type_select, new_name))
                    conn.commit()
                    conn.close()
                    st.success(f"'{new_name}' создано!")
                    st.rerun()
                else:
                    st.error("Введите название!")
        else:
            if not existing_df.empty:
                dish_options = {row['name']: row['id'] for _, row in existing_df.iterrows()}
                selected_name = st.selectbox("Выберите позицию", [""] + list(dish_options.keys()))
                if selected_name != "":
                    st.session_state.selected_dish_id = dish_options[selected_name]
            else:
                st.info("Нет существующих позиций.")

# --- ОСНОВНОЙ ЭКРАН ---
st.title("📋 Технологическая карта")

if st.session_state.selected_dish_id:
    dish_id = st.session_state.selected_dish_id
    
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT name, type FROM dishes WHERE id = ?", (dish_id,))
    dish_data = c.fetchone()
    
    st.subheader(f"{dish_data[0]} ({dish_data[1]})")
    
    # Загрузка фото (только для Блюд)
    if dish_data[1] == "Блюдо":
        uploaded_file = st.file_uploader("Загрузите фото блюда", type=["jpg", "png"])
        if uploaded_file is not None:
            st.image(uploaded_file, caption="Фото блюда", width=300)
    else:
        st.info("Для полуфабрикатов фото не требуется.")
    
    # Добавление ингредиента в ТТК
    st.markdown("**Добавить ингредиент (из справочника):**")
    with st.form("add_ingredient_form"):
        c.execute("SELECT id, name FROM ingredients")
        ing_list = c.fetchall()
        ing_dict = {row[1]: row[0] for row in ing_list}
        
        if not ing_dict:
            st.warning("Справочник пуст. Добавьте ингредиенты в разделе ниже.")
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
    st.info("👈 Выберите или создайте позицию в левой панели, чтобы открыть ТТК.")

# --- СПРАВОЧНИК ИНГРЕДИЕНТОВ (внизу, скрытый) ---
st.markdown("---")
with st.expander("📚 Справочник ингредиентов (Полуфабрикаты)"):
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
                    st.success(f"'{new_ing_name}' добавлен!")
                except sqlite3.IntegrityError:
                    st.error(f"Ингредиент '{new_ing_name}' уже существует!")
                finally:
                    conn.close()
                    st.rerun()
    
    conn = get_db()
    ing_df = pd.read_sql_query("SELECT name as 'Название', price as 'Цена за кг' FROM ingredients", conn)
    conn.close()
    if not ing_df.empty:
        st.dataframe(ing_df, use_container_width=True, hide_index=True)
    else:
        st.info("Справочник пуст.")