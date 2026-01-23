"""
Модуль utils.py для вспомогательных функций.
"""

import os
import requests
import logging
from typing import Dict, Any


def get_stock_price(symbol: str, api_key: str = None) -> float:
    """
    Получает текущую цену акции через Twelve Data API.
    """
    if api_key is None:
        api_key = os.getenv('TWELVE_DATA_API_KEY', 'demo')

    if api_key == 'demo':
        # Заглушка для тестирования
        demo_prices = {
            'AAPL': 185.0, 'TSLA': 245.0, 'GOOGL': 142.0,
            'MSFT': 375.0, 'AMZN': 155.0
        }
        return demo_prices.get(symbol, 100.0)

    try:
        url = f"https://api.twelvedata.com/price?symbol={symbol}&apikey={api_key}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        if 'price' in data:
            return float(data['price'])
        else:
            logging.warning(f"Некорректный ответ API для {symbol}: {data}")
            return 1.0

    except Exception as e:
        logging.error(f"Ошибка получения цены акции {symbol}: {e}")
        return 1.0


def get_currency_rate(currency: str = 'USD') -> float:
    """
    Получает курс валюты к RUB через Twelve Data API.
    """
    api_key = os.getenv('TWELVE_DATA_API_KEY', 'demo')

    if api_key == 'demo':
        # Заглушка для тестирования
        demo_rates = {'USD': 75.0, 'EUR': 85.0, 'CNY': 11.0}
        return demo_rates.get(currency, 1.0)

    try:
        # Twelve Data использует формат USD/RUB
        symbol = f"{currency}/RUB"
        url = f"https://api.twelvedata.com/price?symbol={symbol}&apikey={api_key}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        if 'price' in data:
            return float(data['price'])
        else:
            logging.warning(f"Некорректный ответ API для {symbol}: {data}")
            return 1.0

    except Exception as e:
        logging.error(f"Ошибка получения курса {currency}: {e}")
        return 1.0


def load_transactions_from_excel(file_path: str = "data/operations.xlsx"):
    """
    Загружает транзакции из Excel файла.
    Возвращает pandas DataFrame.
    """
    try:
        import pandas as pd
        df = pd.read_excel(file_path)

        # Преобразуем даты если нужно
        if 'Дата операции' in df.columns:
            df['Дата операции'] = pd.to_datetime(df['Дата операции'], errors='coerce')

        return df
    except Exception as e:
        logging.error(f"Ошибка загрузки файла {file_path}: {e}")
        import pandas as pd
        return pd.DataFrame()
