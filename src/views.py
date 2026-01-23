import pandas as pd
from src.utils import (
    get_currency_rate,
    get_stock_price,
    load_transactions_from_excel,
    parse_datetime,              # <-- ДОБАВИТЬ
    get_greeting_by_hour,        # <-- ДОБАВИТЬ
    filter_transactions_by_month, # <-- ДОБАВИТЬ
    calculate_card_statistics,    # <-- ДОБАВИТЬ
    get_top_transactions_by_amount, # <-- ДОБАВИТЬ
    format_currency_rates,       # <-- ДОБАВИТЬ
    format_stock_prices          # <-- ДОБАВИТЬ
)


"""
Модуль views.py для реализации веб-страниц.
Страницы возвращают JSON данные для фронтенда.
"""

import json
import logging
from datetime import datetime
from typing import Dict, Any, List
from datetime import timedelta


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
        # 1. ПАРСИМ ДАТУ (новая функция из utils.py)
        current_time = parse_datetime(date_time)

        # 2. ОПРЕДЕЛЯЕМ ПРИВЕТСТВИЕ (новая функция из utils.py)
        greeting = get_greeting_by_hour(current_time.hour)

        # 3. ЗАГРУЖАЕМ ТРАНЗАКЦИИ (существующая функция)
        df = load_transactions_from_excel("data/operations.xlsx")

        # 4. ФИЛЬТРУЕМ ПО МЕСЯЦУ (новая функция из utils.py)
        monthly_transactions = filter_transactions_by_month(df, current_time)

        # 5. РАССЧИТЫВАЕМ ДАННЫЕ ПО КАРТАМ (новая функция из utils.py)
        cards_data = calculate_card_statistics(monthly_transactions)

        # 6. ПОЛУЧАЕМ ТОП-5 ТРАНЗАКЦИЙ (новая функция из utils.py)
        top_transactions = get_top_transactions_by_amount(monthly_transactions, n=5)

        # 7. ПОЛУЧАЕМ КУРСЫ ВАЛЮТ (новая функция из utils.py)
        currency_rates = format_currency_rates(["USD", "EUR"])

        # 8. ПОЛУЧАЕМ ЦЕНЫ АКЦИЙ (новая функция из utils.py)
        stock_prices = format_stock_prices(["AAPL", "TSLA", "GOOGL", "MSFT", "AMZN"])

        # 9. ФОРМИРУЕМ ОТВЕТ
        response = {
            "greeting": greeting,
            "cards": cards_data,
            "top_transactions": top_transactions,
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        return json.dumps(response, ensure_ascii=False, indent=2)

    except ValueError as e:
        # Ошибка парсинга даты
        logger.error(f"Некорректный формат даты: {date_time}")
        return json.dumps({
            "error": str(e),
            "received": date_time
        }, ensure_ascii=False)

    except Exception as e:
        # Общая ошибка
        logger.error(f"Ошибка в main_page: {e}")
        return json.dumps({
            "error": str(e),
            "date_time": date_time
        }, ensure_ascii=False, indent=2)


def events_page(date_str: str, period: str = "M") -> str:
    """
    Страница «События».

    Принимает дату и период для анализа.
    Возвращает JSON-ответ с данными о расходах и поступлениях.

    Args:
        date_str: Дата в формате 'YYYY-MM-DD'
        period: Период ('W' - неделя, 'M' - месяц, 'Y' - год, 'ALL' - все)

    Returns:
        JSON-строка с данными для страницы событий
    """
    logger = logging.getLogger(__name__)
    logger.info(f"Запрос страницы событий: дата={date_str}, период={period}")

    try:
        # 1. Парсим дату
        current_date = datetime.strptime(date_str, "%Y-%m-%d")

        # 2. Загружаем транзакции
        df = load_transactions_from_excel("data/operations.xlsx")

        if df.empty:
            return json.dumps({
                "error": "Нет данных для анализа",
                "date": date_str,
                "period": period
            }, ensure_ascii=False)

        # 3. Определяем диапазон дат по периоду
        if period == "W":  # Неделя
            start_date = current_date - timedelta(days=current_date.weekday())
            end_date = start_date + timedelta(days=6)
        elif period == "M":  # Месяц (по умолчанию)
            start_date = current_date.replace(day=1)
            next_month = current_date.replace(day=28) + timedelta(days=4)
            end_date = next_month - timedelta(days=next_month.day)
        elif period == "Y":  # Год
            start_date = current_date.replace(month=1, day=1)
            end_date = current_date.replace(month=12, day=31)
        else:  # "ALL" - все данные до даты
            start_date = df['Дата операции'].min()
            end_date = current_date

        # 4. Фильтруем транзакции по периоду
        mask = (df['Дата операции'] >= start_date) & (df['Дата операции'] <= end_date)
        period_transactions = df[mask].copy()

        # 5. Рассчитываем расходы
        expenses_df = period_transactions[period_transactions['Сумма операции'] > 0]
        expenses_total = expenses_df['Сумма операции'].sum()

        # Группируем по категориям (топ-7)
        expenses_by_category = expenses_df.groupby('Категория')['Сумма операции'].sum()
        expenses_top = expenses_by_category.nlargest(7)

        main_expenses = []
        for category, amount in expenses_top.items():
            main_expenses.append({
                "category": str(category),
                "amount": round(float(amount), 2)
            })

        # 6. Рассчитываем поступления
        income_df = period_transactions[period_transactions['Сумма операции'] < 0]
        income_total = abs(income_df['Сумма операции'].sum())

        income_by_category = income_df.groupby('Категория')['Сумма операции'].sum().abs()
        income_top = income_by_category.nlargest(10)

        main_income = []
        for category, amount in income_top.items():
            main_income.append({
                "category": str(category),
                "amount": round(float(amount), 2)
            })

        # 7. Получаем курсы валют и акции (используем существующие функции)
        currency_rates = format_currency_rates(["USD", "EUR"])
        stock_prices = format_stock_prices(["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"])

        # 8. Формируем ответ
        response = {
            "expenses": {
                "total_amount": round(float(expenses_total), 2),
                "main": main_expenses,
                "transfers_and_cash": []  # Можно добавить логику для наличных/переводов
            },
            "income": {
                "total_amount": round(float(income_total), 2),
                "main": main_income
            },
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        return json.dumps(response, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Ошибка в events_page: {e}")
        return json.dumps({
            "error": str(e),
            "date": date_str,
            "period": period
        }, ensure_ascii=False, indent=2)
