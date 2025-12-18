from datetime import datetime
import requests as rq
import pandas as pd
import plotly.graph_objects as go

def get_season():
    month_to_season = {12: "winter", 1: "winter", 2: "winter",
                    3: "spring", 4: "spring", 5: "spring",
                    6: "summer", 7: "summer", 8: "summer",
                    9: "autumn", 10: "autumn", 11: "autumn"}

    now = datetime.now()
    month = now.month

    return month_to_season[month]


def get_MA_data(df_orig, city, win_size):
    df = df_orig.copy()
    df = df[df['city']==city]
    df['timestamp'] = pd.to_datetime(df['timestamp'], format='%Y-%m-%d')
    df.set_index('timestamp', inplace=True)
    df['mean_temp'] = df['temperature'].transform(lambda x: x.rolling(window=win_size, min_periods=1).mean())
    std_temp = df['temperature'].transform(lambda x: x.rolling(window=win_size, min_periods=1).std())

    df['lo_bo'] = df['mean_temp'] - 2 * std_temp
    df['up_bo'] = df['mean_temp'] + 2 * std_temp
    
    return df

def plot_history(df, city, win_size):
    df = get_MA_data(df, city, win_size)
    # Т.к. я дальтоник и мне трудно различать цвета, их подобрал ChatGPT
    # Некоторую красоту на графике навел DeepSeek
    fig = go.Figure()

    out_mask = (df['temperature'] < df['lo_bo']) | (df['temperature'] > df['up_bo'])

    fig.add_trace(go.Scatter(x=df.index, y=df['up_bo'], mode='lines', line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=df.index, y=df['lo_bo'], mode='lines', line=dict(width=0), fill='tonexty', fillcolor='rgba(56, 126, 184, 0.20)', name='Доверительный интервал'))
    fig.add_trace(go.Scatter(x=df.index, y=df['mean_temp'], mode='lines', line=dict(color='#1F77B4', width=2), name=f'Скользящее среднее (w={win_size})'))
    fig.add_trace(go.Scatter(x=df.index, y=df['temperature'], mode='lines+markers', line=dict(color='#4D4D4D', width=1),
        marker=dict(
            color=['#D62728' if out else 'green' for out in out_mask],
            size=[8 if out else 0 for out in out_mask]),
        name='Температура'))
    fig.update_layout(
        title=f'Температура с доверительным интервалом для {city}',
        xaxis_title='День',
        yaxis_title='Температура',
        template='plotly_white')

    return fig


def get_describe(df):
    df_temp = df.copy()
    df_temp['timestamp'] = pd.to_datetime(df_temp['timestamp'], format='%Y-%m-%d')
    df_temp.set_index('timestamp', inplace=True)

    # с окном
    df_temp['mean_temp'] = df_temp.groupby('city')['temperature'].transform(lambda x: x.rolling(window=30, min_periods=1).mean())
    df_temp['std_temp'] = df_temp.groupby('city')['temperature'].transform(lambda x: x.rolling(window=30, min_periods=1).std())

    # первые значения std для каждого города - nan, но это просто нулевое отклонение от среднего, так как среднее и есть значение. Заменим на ноль
    df_temp['std_temp'] = df_temp['std_temp'].fillna(0)

    # по сезонам
    df_temp['season_mean'] = df_temp.groupby(['city', 'season'])['temperature'].transform('mean')
    df_temp['season_std'] = df_temp.groupby(['city', 'season'])['temperature'].transform('std')

    # аномалии
    df_temp['is_anomaly'] = ((df_temp['temperature'] < df_temp['mean_temp'] - 2 * df_temp['std_temp']) | 
                            (df_temp['temperature'] > df_temp['mean_temp'] + 2 * df_temp['std_temp']))
    
    return df_temp


def show_describe(df):
    desc_df = df[['city', 'temperature', 'season']].groupby(['city', 'season']).agg(['mean', 'std']).rename(columns={'temperature': 'Описательные статистики', 
                                                                                                                     'mean': 'Среднее значение', 
                                                                                                                     'std': 'Стандартное отклонение'})
    
    return desc_df


def get_real_temp(CITY, API_KEY):
    url = f"http://api.openweathermap.org/data/2.5/weather?q={CITY}&appid={API_KEY}&units=metric"
    response = rq.get(url)
    if response.status_code == 200:
        data = response.json()
        return data['main']['temp']
    elif response.status_code == 401:
        return '401'
    else:
        raise ValueError('Ошибка при запросе данных')
        

def check_anomaly(df, CITY, API):
    SEASON = get_season()
    part_df = df[(df['city'] == CITY) & (df['season'] == SEASON)]
    mean_season_temp = part_df.iloc[0]['season_mean']
    std_season_temp = part_df.iloc[0]['season_std']
    try:
        cur_temp = get_real_temp(CITY, API)
        if cur_temp == '401':
            return (0, 0, '401')
        lo_bound = mean_season_temp - 2 * std_season_temp
        up_bound = mean_season_temp + 2 * std_season_temp
        if cur_temp > up_bound:
            return (cur_temp, abs(cur_temp) - abs(up_bound), 'up')
        if cur_temp < lo_bound:
            return (cur_temp, abs(cur_temp) - abs(up_bound), 'lo')
        else:
            return (cur_temp, 0, 0)
    except:
        raise ValueError('Ошибка при запросе данных') 