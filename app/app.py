import streamlit as st
import pandas as pd
from Utils import get_describe, show_describe, check_anomaly, plot_history

st.title("Глистметео")

st.subheader("Загрузка CSV файла")

def_data = st.checkbox("Использовать пример данных")

if not def_data:
    uploaded_file = st.file_uploader(
        "Загрузите CSV файл с данными о погоде", 
        type=['csv'],
        help="Файл должен содержать колонки: city, temperature, season",
        key="csv_uploader")
else:
    uploaded_file = 'app/Data/temperature_data.csv'

if uploaded_file:
    df = pd.read_csv(uploaded_file)
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='%Y-%m-%d')
    df_new = get_describe(df)


    cities = df['city'].unique()
    st.subheader("Данные о погоде и климате в конкретному городе")
    city = st.selectbox("Город", cities)
    API = st.text_input("API-KEY", help='Введите ваш API к сервису OpenWeatherMap')
    if API:
        cur_temp, diff, status = check_anomaly(df_new, city, API)
        if status == '401':
            st.error('{"cod":401, "message": "Invalid API key. Please see https://openweathermap.org/faq#error401 for more info.}', icon="🚨")

        # редактирование, чтобы выглядело все красиво с эмодзи выполнил DeepSeek (преобразовал мой исзодный код, но и код DeepSeek'а я еле сделал адекватным)
        elif status == 'up':
            col_1, col_2 = st.columns(2)
            with col_1:
                st.write("")
                st.metric("🌡️ Текущая температура", f"{cur_temp:.1f}°C", f"+{abs(diff):.1f}°C", "inverse")
                st.write("")
            
            with col_2:
                st.write("")
                st.markdown("### 🔥 **Выше нормы**")
                st.write(f"Температура **на {abs(diff):.1f}°C выше** сезонного среднего")
                st.write("")
        elif status == 'lo':
            col_1, col_2 = st.columns(2)
            with col_1:
                st.write("")
                st.metric("🌡️ Текущая температура", f"{cur_temp:.1f}°C", f"-{abs(diff):.1f}°C", delta_color="inverse")
                st.write("")
            
            with col_2:
                st.write("")
                st.markdown("### ❄️ **Ниже нормы**")
                st.write(f"Температура **на {abs(diff):.1f}°C ниже** сезонного среднего")
                st.write("")
        else:
            col_1, col_2 = st.columns(2)
            with col_1:
                st.write("")
                st.write("")
                st.metric("🌡️ Текущая температура", f"{cur_temp:.1f}°C")
                st.write("")
            
            with col_2:
                st.write("")
                st.markdown("### ✅ **В норме**")
                st.write("Температура соответствует сезонным значениям")
                st.write("")

    describe_df = show_describe(df)
    st.dataframe(describe_df.loc[city])
    st.subheader("График температуры со скользящим среднем")
    win_size = st.slider("Окно для среднего", min_value=2, max_value=365, value=30)
    fig = plot_history(df, city, win_size)
    st.plotly_chart(fig, width='stretch')

    st.subheader("Полные истоические данные с описательной статистикой")
    st.dataframe(df_new)
