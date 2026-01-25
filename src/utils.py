"""
Модуль utils.py для вспомогательных функций.
"""

import json
import logging
import os
from datetime import datetime
from typing import Dict, List, Optional

import pandas as pd
import requests


def get_stock_price(symbol: str, api_key: Optional[str] = None) -> float:
    """
    Получает текущую цену акции через Twelve Data API.
    """
    if api_key is None:
        api_key = os.getenv("TWELVE_DATA_API_KEY", "demo")

    if api_key == "demo":
        # Заглушка для тестирования
        demo_prices = {"AAPL": 185.0, "TSLA": 245.0, "GOOGL": 142.0, "MSFT": 375.0, "AMZN": 155.0}
        return demo_prices.get(symbol, 100.0)

    try:
        url = f"https://api.twelvedata.com/price?symbol={symbol}&apikey={api_key}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        if "price" in data:
            return float(data["price"])
        else:
            logging.warning(f"Некорректный ответ API для {symbol}: {data}")
            return 1.0

    except Exception as e:
        logging.error(f"Ошибка получения цены акции {symbol}: {e}")
        return 1.0


def get_currency_rate(currency: str, api_key: Optional[str] = None) -> float:
    """
    Получает курс валюты к RUB через Twelve Data API.
    """
    api_key = os.getenv("TWELVE_DATA_API_KEY", "demo")

    if api_key == "demo":
        # Заглушка для тестирования
        demo_rates = {"USD": 75.0, "EUR": 85.0, "CNY": 11.0}
        return demo_rates.get(currency, 1.0)

    try:
        # Twelve Data использует формат USD/RUB
        symbol = f"{currency}/RUB"
        url = f"https://api.twelvedata.com/price?symbol={symbol}&apikey={api_key}"
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        data = response.json()
        if "price" in data:
            return float(data["price"])
        else:
            logging.warning(f"Некорректный ответ API для {symbol}: {data}")
            return 1.0

    except Exception as e:
        logging.error(f"Ошибка получения курса {currency}: {e}")
        return 1.0


def load_transactions_from_excel(file_path: str = "data/operations.xlsx") -> pd.DataFrame:
    """
    Загружает транзакции из Excel файла.
    Возвращает pandas DataFrame.
    """
    try:
        import pandas as pd

        df = pd.read_excel(file_path)

        # Преобразуем даты если нужно
        if "Дата операции" in df.columns:
            df["Дата операции"] = pd.to_datetime(df["Дата операции"], format="%d.%m.%Y %H:%M:%S", errors="coerce")
        return df
    except Exception as e:
        logging.error(f"Ошибка загрузки файла {file_path}: {e}")
        import pandas as pd

        return pd.DataFrame()


logger = logging.getLogger(__name__)


def parse_datetime(date_str: str) -> datetime:
    """
    Парсит дату из строки формата 'YYYY-MM-DD HH:MM:SS'.

    Args:
        date_str: Дата в формате строки

    Returns:
        Объект datetime

    Raises:
        ValueError: Если неверный формат даты
    """
    try:
        return datetime.strptime(date_str, "%Y-%m-%d %H:%M:%S")
    except ValueError as e:
        logger.error(f"Ошибка парсинга даты {date_str}: {e}")
        raise ValueError("Некорректный формат даты. Ожидается: YYYY-MM-DD HH:MM:SS")


def get_greeting_by_hour(hour: int) -> str:
    """
    Определяет приветствие по часу суток.

    Args:
        hour: Час (0-23)

    Returns:
        Приветствие: 'Доброе утро/день/вечер/ночи'
    """
    if 5 <= hour < 12:
        return "Доброе утро"
    elif 12 <= hour < 18:
        return "Добрый день"
    elif 18 <= hour < 23:
        return "Добрый вечер"
    else:
        return "Доброй ночи"


def filter_transactions_by_month(df: pd.DataFrame, date: datetime) -> pd.DataFrame:
    """
    Фильтрует транзакции по текущему месяцу.

    Args:
        df: DataFrame с транзакциями
        date: Дата для определения месяца

    Returns:
        Отфильтрованный DataFrame
    """
    if df.empty or "Дата операции" not in df.columns:
        return pd.DataFrame()

    start_of_month = date.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    mask = (df["Дата операции"] >= start_of_month) & (df["Дата операции"] <= date)
    return df[mask].copy()


def calculate_card_statistics(df: pd.DataFrame) -> List[Dict]:
    """
    Рассчитывает статистику по банковским картам.

    Args:
        df: DataFrame с транзакциями

    Returns:
        Список словарей с данными по картам
    """
    if df.empty or "Номер карты" not in df.columns:
        return []

    cards_data = []
    df["last_digits"] = df["Номер карты"].astype(str).str[-4:]

    for last_digits, group in df.groupby("last_digits"):
        expenses = group[group["Сумма операции"] < 0]["Сумма операции"].sum()
        cashback = expenses / 100

        cards_data.append(
            {
                "last_digits": last_digits,
                "total_spent": round(float(expenses), 2),
                "cashback": round(float(cashback), 2),
            }
        )

    return cards_data


def get_top_transactions_by_amount(df: pd.DataFrame, n: int = 5) -> List[Dict]:
    """
    Возвращает топ-N транзакций по сумме платежа.

    Args:
        df: DataFrame с транзакциями
        n: Количество транзакций в топе

    Returns:
        Список словарей с данными транзакций
    """
    if df.empty or "Сумма платежа" not in df.columns:
        return []

    top_transactions = []
    top_df = df.nlargest(n, "Сумма платежа")

    for _, row in top_df.iterrows():
        date_str = row["Дата операции"].strftime("%d.%m.%Y") if pd.notna(row["Дата операции"]) else ""

        top_transactions.append(
            {
                "date": date_str,
                "amount": float(row["Сумма платежа"]),
                "category": str(row.get("Категория", "")),
                "description": str(row.get("Описание", "")),
            }
        )

    return top_transactions


def format_currency_rates(currencies: List[str]) -> List[Dict]:
    """
    Форматирует курсы валют для JSON ответа.

    Args:
        currencies: Список кодов валют

    Returns:
        Список словарей с курсами валют
    """
    result = []
    for currency in currencies:
        rate = get_currency_rate(currency)
        result.append({"currency": currency, "rate": round(rate, 2)})

    df = pd.DataFrame(result)
    logger.info("Курсы валют:")
    logger.info(df.to_string())

    json.dumps(result)
    logger.info(f"Сформированы курсы {len(currencies)} валют")

    return result


def format_stock_prices(stocks: List[str]) -> List[Dict]:
    """
    Форматирует цены акций для JSON ответа.

    Args:
        stocks: Список символов акций

    Returns:
        Список словарей с ценами акций
    """
    result = []
    for stock in stocks:
        price = get_stock_price(stock)
        result.append({"stock": stock, "price": round(price, 2)})

    df = pd.DataFrame(result)
    logger.info(f"Цены акций:\n{df.to_string()}")

    logger.info(f"Сформированы цены {len(stocks)} акций")

    return result
