import pandas as pd
from src.utils import get_currency_rate, get_stock_price, load_transactions_from_excel


"""
Модуль views.py для реализации веб-страниц.
Страницы возвращают JSON данные для фронтенда.
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List


def main_page(date_time: str) -> str:
    """
    Страница «Главная».

    Принимает строку с датой и временем в формате YYYY-MM-DD HH:MM:SS.
    Возвращает JSON-ответ с данными для главной страницы.

    Args:
        date_time: Дата и время в формате 'YYYY-MM-DD HH:MM:SS'

    Returns:
        JSON-строка с данными для главной страницы
    """
    logger = logging.getLogger(__name__)
    logger.info(f"Запрос главной страницы для даты: {date_time}")

    try:
        # Парсим дату из строки
        try:
            current_time = datetime.strptime(date_time, "%Y-%m-%d %H:%M:%S")
        except ValueError as e:
            logger.error(f"Некорректный формат даты: {date_time}")
            return json.dumps({
                "error": f"Некорректный формат даты. Ожидается: YYYY-MM-DD HH:MM:SS",
                "received": date_time
            }, ensure_ascii=False)

        # Определяем приветствие по времени суток
        hour = current_time.hour
        if 5 <= hour < 12:
            greeting = "Доброе утро"
        elif 12 <= hour < 18:
            greeting = "Добрый день"
        elif 18 <= hour < 23:
            greeting = "Добрый вечер"
        else:
            greeting = "Доброй ночи"

        # 1. ЗАГРУЖАЕМ ТРАНЗАКЦИИ
        df = load_transactions_from_excel("data/operations.xlsx")

        # 2. ФИЛЬТРУЕМ ПО ТЕКУЩЕМУ МЕСЯЦУ
        start_of_month = current_time.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

        if not df.empty and 'Дата операции' in df.columns:
            mask = (df['Дата операции'] >= start_of_month) & (df['Дата операции'] <= current_time)
            monthly_transactions = df[mask].copy()
        else:
            monthly_transactions = pd.DataFrame()

        # 3. РАССЧИТЫВАЕМ ДАННЫЕ ПО КАРТАМ
        cards_data = []
        if not monthly_transactions.empty and 'Номер карты' in monthly_transactions.columns:
            monthly_transactions['last_digits'] = monthly_transactions['Номер карты'].astype(str).str[-4:]

            for last_digits, group in monthly_transactions.groupby('last_digits'):
                expenses = group[group['Сумма операции'] > 0]['Сумма операции'].sum()
                cashback = expenses / 100

                cards_data.append({
                    "last_digits": last_digits,
                    "total_spent": round(float(expenses), 2),
                    "cashback": round(float(cashback), 2)
                })

        # 4. НАХОДИМ ТОП-5 ТРАНЗАКЦИЙ
        top_transactions = []
        if not monthly_transactions.empty and 'Сумма платежа' in monthly_transactions.columns:
            top_5 = monthly_transactions.nlargest(5, 'Сумма платежа')

            for _, row in top_5.iterrows():
                date_str = row['Дата операции'].strftime("%d.%m.%Y") if pd.notna(row['Дата операции']) else ""

                top_transactions.append({
                    "date": date_str,
                    "amount": float(row['Сумма платежа']),
                    "category": str(row.get('Категория', '')),
                    "description": str(row.get('Описание', ''))
                })

        # 5. ПОЛУЧАЕМ КУРСЫ ВАЛЮТ
        currency_rates = [
            {"currency": "USD", "rate": round(get_currency_rate("USD"), 2)},
            {"currency": "EUR", "rate": round(get_currency_rate("EUR"), 2)}
        ]

        # 6. ПОЛУЧАЕМ ЦЕНЫ АКЦИЙ
        stock_prices = [
            {"stock": "AAPL", "price": round(get_stock_price("AAPL"), 2)},
            {"stock": "TSLA", "price": round(get_stock_price("TSLA"), 2)},
            {"stock": "GOOGL", "price": round(get_stock_price("GOOGL"), 2)},
            {"stock": "MSFT", "price": round(get_stock_price("MSFT"), 2)},
            {"stock": "AMZN", "price": round(get_stock_price("AMZN"), 2)}
        ]

        # 7. ФОРМИРУЕМ ОТВЕТ
        response = {
            "greeting": greeting,
            "cards": cards_data,
            "top_transactions": top_transactions,
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        return json.dumps(response, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Ошибка в main_page: {e}")
        return json.dumps({
            "error": str(e),
            "date_time": date_time
        }, ensure_ascii=False, indent=2)
