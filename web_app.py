# --- БОКОВАЯ ПАНЕЛЬ (Создание) ---
st.sidebar.title("🏢 Ресторан Tootsie")
st.sidebar.markdown("---")
st.sidebar.header("Создать новую позицию")

# Инициализация переменных в памяти, чтобы они не сбрасывались
if 'step' not in st.session_state:
    st.session_state.step = 1
if 'new_category' not in st.session_state:
    st.session_state.new_category = None

# ШАГ 1: Выбор категории
with st.sidebar.expander("1. Категория", expanded=True):
    new_category = st.selectbox("Выберите категорию", ["", "Кухня", "Бар", "Хозтовары"], key="cat_select")
    if new_category != "" and new_category != st.session_state.new_category:
        st.session_state.new_category = new_category
        st.session_state.step = 2 # Переходим к следующему шагу
        st.rerun()

# ШАГ 2: Выбор цеха (появляется только если выбрана Кухня)
if st.session_state.new_category == "Кухня":
    with st.sidebar.expander("2. Цех", expanded=True):
        new_station = st.selectbox("Выберите цех", ["", "Холодный цех", "Горячий цех", "Гриль", "Бургерная", "Пицца", "Суши-бар", "Кондитерская", "Заготовка"], key="station_select")
        if new_station != "":
            st.session_state.new_station = new_station

# ШАГ 3: Выбор типа (появляется только если выбран цех или категория не кухня)
if (st.session_state.new_category == "Кухня" and "new_station" in st.session_state) or (st.session_state.new_category in ["Бар", "Хозтовары"]):
    with st.sidebar.expander("3. Тип", expanded=True):
        new_type = st.radio("Блюдо или Полуфабрикат?", ["Блюдо", "Полуфабрикат"], key="type_select")

# ШАГ 4: Ввод названия (появляется только после выбора типа)
if 'new_type' in st.session_state or (st.session_state.new_category in ["Бар", "Хозтовары"] and 'new_type' in st.session_state):
    with st.sidebar.expander("4. Название", expanded=True):
        new_name = st.text_input("Введите название позиции", key="name_input")
        
        if st.button("Создать позицию"):
            if new_name:
                conn = get_db()
                c = conn.cursor()
                
                # Если категория не кухня, ставим "Основной" вместо цеха
                final_station = st.session_state.get('new_station', 'Основной')
                
                c.execute("INSERT INTO dishes (category, station, type, name) VALUES (?, ?, ?, ?)",
                          (st.session_state.new_category, final_station, new_type, new_name))
                conn.commit()
                conn.close()
                
                st.sidebar.success(f"'{new_name}' создано!")
                
                # Сбрасываем шаги назад
                st.session_state.step = 1
                st.session_state.new_category = None
                st.session_state.pop('new_station', None)
                st.rerun()
            else:
                st.sidebar.error("Введите название!")