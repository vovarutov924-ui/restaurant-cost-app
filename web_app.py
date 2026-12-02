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
        grams REAL NOT NULL)''')
    
    conn.commit()
    conn.close()

init_db()

# Инициализация сессии
if 'selected_dish_id' not in st.session_state:
    st.session_state.selected_dish_id = None
if 'cat' not in st.session_state:
    st.session_state.cat = None
if 'station' not in st.session_state:
    st.session_state.station = None
if 'd_type' not in st.session_state:
    st.session_state.d_type = None

# --- БОКОВАЯ ПАНЕЛЬ ---
st.sidebar.title("🏢 Ресторан Tootsie")
st.sidebar.markdown("---")

# ШАГ 1
st.sidebar.subheader("1. Категория")
new_cat = st.sidebar.selectbox("Выберите категорию", ["", "Кухня", "Бар", "Хозтовары"], key="sb_cat", label_visibility="collapsed")
if new_cat != st.session_state.cat:
    st.session_state.cat = new_cat
    st.session_state.station = None
    st.session_state.d_type = None
    st.session_state.selected_dish_id = None
    st.rerun()

# ШАГ 2
if st.session_state.cat == "Кухня":
    st.sidebar.subheader("2. Цех")
    new_station = st.sidebar.selectbox("Выберите цех", ["", "Холодный цех", "Горячий цех", "Гриль", "Бургерная", "Пицца", "Суши-бар", "Кондитерская", "Заготовка"], key="sb_station", label_visibility="collapsed")
    if new_station != st.session_state.station:
        st.session_state.station = new_station
        st.session_state.d_type = None
        st.session_state.selected_dish_id = None
        st.rerun()
elif st.session_state.cat in ["Бар", "Хозтовары"]:
    st.session_state.station = "Основной"

# ШАГ 3
if st.session_state.cat and (st.session_state.station or st.session_state.cat in ["Бар", "Хозтовары"]):
    st.sidebar.subheader("3. Тип")
    new_type = st.sidebar.radio("Тип", ["Блюдо", "Полуфабрикат"], key="sb_type", horizontal=True, label_visibility="collapsed")
    if new_type != st.session_state.d_type:
        st.session_state.d_type = new_type
        st.session_state.selected_dish_id = None
        st.rerun()

# ШАГ 4 (Позиция и Справочник)
if st.session_state.d_type:
    st.sidebar.subheader(f"4. {st.session_state.d_type}")
    
    # Получаем существующие позиции
    conn = get_db()
    query = "SELECT id, name FROM dishes WHERE category = ? AND type = ?"
    params = [st.session_state.cat, st.session_state.d_type]
    if st.session_state.cat == "Кухня":
        query += " AND station = ?"
        params.append(st.session_state.station)
    existing_df = pd.read_sql_query(query, conn, params=params)
    
    # Выбор действия
    action = st.sidebar.radio("Действие:", ["Выбрать существующую", "Создать новую"], horizontal=True, label_visibility="collapsed")
    
    if action == "Создать новую":
        new_name = st.sidebar.text_input("Название новой позиции", label_visibility="collapsed", placeholder="Введите название...")
        if st.sidebar.button("Создать"):
            if new_name:
                c = conn.cursor()
                c.execute("INSERT INTO dishes (category, station, type, name) VALUES (?, ?, ?, ?)",
                          (st.session_state.cat, st.session_state.station, st.session_state.d_type, new_name))
                conn.commit()
                # Получаем ID только что созданной позиции
                new_id = c.lastrowid
                # Автоматически выбираем её
                st.session_state.selected_dish_id = new_id
                st.rerun()
    else:
        if not existing_df.empty:
            dish_options = {row['name']: row['id'] for _, row in existing_df.iterrows()}
            selected_name = st.sidebar.selectbox("Выберите позицию", [""] + list(dish_options.keys()), label_visibility="collapsed")
            if selected_name != "":
                st.session_state.selected_dish_id = dish_options[selected_name]
        else:
            st.sidebar.info("Нет созданных позиций.")
    
    # Справочник ингредиентов внутри 4-го шага
    st.sidebar.markdown("---")
    st.sidebar.markdown("**📚 Справочник ингредиентов**")
    with st.sidebar.expander("Управление ингредиентами"):
        with st.form("add_ing"):
            ing_name = st.text_input("Название", placeholder="Сыр Пармезан")
            ing_price = st.number_input("Цена/кг", min_value=0.0)
            if st.form_submit_button("Добавить в справочник"):
                if ing_name and ing_price > 0:
                    try:
                        c = conn.cursor()
                        c.execute("INSERT INTO ingredients (name, price) VALUES (?, ?)", (ing_name, ing_price))
                        conn.commit()
                        st.success("Добавлено!")
                        st.rerun()
                    except:
                        st.error("Такой ингредиент уже есть!")
        
        # Просмотр справочника
        ing_df = pd.read_sql_query("SELECT name as 'Название', price as 'Цена/кг' FROM ingredients", conn)
        st.dataframe(ing_df, use_container_width=True, hide_index=True)
    
    conn.close()

# --- ОСНОВНОЙ ЭКРАН ---
st.title("📋 Технологическая карта")

if st.session_state.selected_dish_id:
    dish_id = st.session_state.selected_dish_id
    conn = get_db()
    c = conn.cursor()
    c.execute("SELECT name, type, category, station FROM dishes WHERE id = ?", (dish_id,))
    dish_data = c.fetchone()
    
    st.subheader(f"{dish_data[0]}")
    st.caption(f"Категория: {dish_data[2]} | Цех: {dish_data[3]} | Тип: {dish_data[1]}")
    
    if dish_data[1] == "Блюдо":
        uploaded_file = st.file_uploader("Загрузите фото блюда", type=["jpg", "png", "jpeg"])
        if uploaded_file is not None:
            st.image(uploaded_file, width=300)
    
    st.markdown("---")
    st.markdown("**Добавить ингредиент в ТТК:**")
    with st.form("add_recipe"):
        c.execute("SELECT id, name FROM ingredients")
        ing_list = c.fetchall()
        ing_dict = {row[1]: row[0] for row in ing_list}
        
        if not ing_dict:
            st.warning("Справочник пуст. Добавьте ингредиенты в боковой панели.")
            selected_ing = None
        else:
            selected_ing = st.selectbox("Выберите ингредиент", list(ing_dict.keys()))
        
        ing_grams = st.number_input("Вес брутто (г)", min_value=0.0)
        
        if st.form_submit_button("Добавить в рецепт"):
            if selected_ing and ing_grams > 0:
                ing_id = ing_dict[selected_ing]
                c.execute("INSERT INTO recipes (dish_id, ingredient_id, grams) VALUES (?, ?, ?)", (dish_id, ing_id, ing_grams))
                conn.commit()
                st.success(f"'{selected_ing}' добавлен!")
                st.rerun()
    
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
    st.info("👈 Завершите выбор в левой панели (Категория -> Цех -> Тип -> Позиция), чтобы открыть ТТК.")