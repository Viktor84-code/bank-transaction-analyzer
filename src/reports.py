# src/reports.py
import json
import logging
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Dict, List, Optional  # noqa: F401

import pandas as pd


def convert_date_column(df: pd.DataFrame, column_name: str = "Дата операции") -> pd.DataFrame:
    """
    Безопасно конвертирует столбец с датами.
    Поддерживает все форматы: YYYY-MM-DD, YYYY-MM-DD HH:MM:SS, и т.д.
    """
    df = df.copy()

    if column_name not in df.columns:
        return df

    # Пробуем разные способы конвертации
    try:
        # Способ 1: автоопределение
        df[column_name] = pd.to_datetime(df[column_name], format="mixed")
    except Exception:
        try:
            # Способ 2: без параметров
            df[column_name] = pd.to_datetime(df[column_name])
        except Exception:
            # Способ 3: игнорируем ошибки
            df[column_name] = pd.to_datetime(df[column_name], errors="coerce")

    return df


def parse_date_string(date_str: str) -> datetime:
    """
    Парсит строку даты в любом формате: YYYY-MM-DD или YYYY-MM-DD HH:MM:SS

    Args:
        date_str: Строка с датой

    Returns:
        Объект datetime
    """
    formats = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d"]
    for fmt in formats:
        try:
            return datetime.strptime(date_str, fmt)
        except ValueError:
            continue
    raise ValueError(f"Неверный формат даты: {date_str}")


logger = logging.getLogger(__name__)


# 1. Сначала делаем декоратор для сохранения отчётов в файл
def save_report_to_file(filename: Optional[str] = None):
    """
    Декоратор для сохранения результатов отчёта в файл.

    Args:
        filename: Имя файла для сохранения. Если None - генерируется автоматически.
    """

    def decorator(func):
        """Декоратор функции для сохранения результатов в файл."""
        @wraps(func)
        def wrapper(*args, **kwargs):
            """Обёртка, которая выполняет функцию и сохраняет результат."""
            # Вызываем функцию и получаем результат
            result = func(*args, **kwargs)

            # Генерируем имя файла если не указано
            if filename is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                report_name = func.__name__
                file_name = f"report_{report_name}_{timestamp}.json"
            else:
                file_name = filename

            # Сохраняем результат в файл
            try:
                with open(file_name, "w", encoding="utf-8") as f:
                    if isinstance(result, (dict, list)):
                        json.dump(result, f, ensure_ascii=False, indent=2)
                    else:
                        f.write(str(result))
                logger.info(f"Отчёт сохранён в файл: {file_name}")
            except Exception as e:
                logger.error(f"Ошибка сохранения отчёта: {e}")

            return result

        return wrapper

    return decorator


# 2. Функция отчёта "Траты по категории"
@save_report_to_file()
def spending_by_category(transactions: pd.DataFrame, category: str, date: Optional[str] = None) -> dict:
    """
    Отчёт "Траты по категории".

    Рассчитывает траты по заданной категории за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями
        category: Название категории для анализа
        date: Дата отсчёта (формат 'YYYY-MM-DD'). Если None - текущая дата.

    Returns:
        Словарь с результатами анализа
    """
    logger.info(f"Старт отчёта 'Траты по категории' для категории: {category}")

    try:
        # Определяем дату отсчёта
        if date is None:
            reference_date = datetime.now()
        else:
            reference_date = parse_date_string(date)

        # Вычисляем дату 3 месяца назад
        three_months_ago = reference_date - timedelta(days=90)

        # Преобразуем даты в DataFrame
        transactions["Дата операции"] = pd.to_datetime(transactions["Дата операции"], format="mixed")
        # Фильтруем по периоду и категории
        mask = (
            (transactions["Дата операции"] >= three_months_ago)
            & (transactions["Дата операции"] <= reference_date)
            & (transactions["Категория"] == category)
        )

        filtered_data = transactions[mask]

        # Считаем статистику
        total_spent = filtered_data["Сумма операции"].sum()
        transaction_count = len(filtered_data)
        avg_transaction = total_spent / transaction_count if transaction_count > 0 else 0
        fixed_transactions = []
        for _, row in filtered_data.iterrows():
            fixed_row = {}
            for col_name, value in row.items():
                if isinstance(value, pd.Timestamp):
                    fixed_row[col_name] = value.strftime("%Y-%m-%d %H:%M:%S")
                else:
                    fixed_row[col_name] = value
            fixed_transactions.append(fixed_row)

        # Формируем ответ
        response = {
            "report_name": "spending_by_category",
            "category": category,
            "period_start": three_months_ago.strftime("%Y-%m-%d"),
            "period_end": reference_date.strftime("%Y-%m-%d"),
            "total_spent": round(float(total_spent), 2),
            "transaction_count": int(transaction_count),
            "average_transaction": round(float(avg_transaction), 2),
            "transactions": fixed_transactions,  # ✅ Теперь используем
        }

        logger.info(f"Отчёт готов: {transaction_count} транзакций на сумму {total_spent:.2f} ₽")
        return response

    except Exception as e:
        logger.error(f"Ошибка в отчёте spending_by_category: {e}")
        return {"error": str(e), "report_name": "spending_by_category", "category": category}


# 3. Функция отчёта "Траты по дням недели"
@save_report_to_file()
def spending_by_weekday(transactions: pd.DataFrame, date: Optional[str] = None) -> dict:
    """
    Отчёт "Траты по дням недели".

    Рассчитывает средние траты по дням недели за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями
        date: Дата отсчёта (формат 'YYYY-MM-DD'). Если None - текущая дата.

    Returns:
        Словарь со средними тратами по дням недели
    """
    logger.info("Старт отчёта 'Траты по дням недели'")

    try:
        # Определяем дату отсчёта
        if date is None:
            reference_date = datetime.now()
        else:
            reference_date = parse_date_string(date)

        # Вычисляем дату 3 месяца назад
        three_months_ago = reference_date - timedelta(days=90)

        # Преобразуем даты в DataFrame ← ИСПРАВЛЕНИЕ ТУТ!
        transactions["Дата операции"] = pd.to_datetime(
            transactions["Дата операции"], format="mixed"  # ← НОВЫЙ pandas!
        )
        # Удаляем строки с невалидными датами (если есть)
        transactions = transactions.dropna(subset=["Дата операции"])

        # Фильтруем по периоду и положительным суммам (расходы)
        mask = (
            (transactions["Дата операции"] >= three_months_ago)
            & (transactions["Дата операции"] <= reference_date)
            & (transactions["Сумма операции"] > 0)
        )

        filtered_data = transactions[mask].copy()

        if len(filtered_data) == 0:
            return {
                "report_name": "spending_by_weekday",
                "period_start": three_months_ago.strftime("%Y-%m-%d"),
                "period_end": reference_date.strftime("%Y-%m-%d"),
                "message": "Нет данных за указанный период",
                "weekday_stats": {},
            }

        # Добавляем день недели (0=понедельник, 6=воскресенье)
        filtered_data["День недели"] = filtered_data["Дата операции"].dt.dayofweek
        filtered_data["День недели название"] = filtered_data["Дата операции"].dt.day_name(locale="ru_RU")

        # Группируем по дням недели
        weekday_stats = {}
        days_of_week = ["Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота", "Воскресенье"]

        for day_num, day_name in enumerate(days_of_week):
            day_data = filtered_data[filtered_data["День недели"] == day_num]

            if len(day_data) > 0:
                total = day_data["Сумма операции"].sum()
                avg = total / len(day_data)
                weekday_stats[day_name] = {
                    "total_spent": round(float(total), 2),
                    "transaction_count": int(len(day_data)),
                    "average_spent": round(float(avg), 2),
                }
            else:
                weekday_stats[day_name] = {"total_spent": 0.0, "transaction_count": 0, "average_spent": 0.0}

        # Формируем ответ
        response = {
            "report_name": "spending_by_weekday",
            "period_start": three_months_ago.strftime("%Y-%m-%d"),
            "period_end": reference_date.strftime("%Y-%m-%d"),
            "total_days_in_period": 90,
            "total_transactions": int(len(filtered_data)),
            "total_spent": round(float(filtered_data["Сумма операции"].sum()), 2),
            "weekday_stats": weekday_stats,
        }
        print(f"[DEBUG] Всего транзакций: {len(transactions)}")
        print(f"[DEBUG] Отфильтровано: {len(filtered_data)}")

        if len(filtered_data) > 0:
            print(f"[DEBUG] Отфильтрованные даты: {filtered_data['Дата операции'].tolist()}")
            print(f"[DEBUG] Отфильтрованные суммы: {filtered_data['Сумма операции'].tolist()}")
            print(f"[DEBUG] Общая сумма: {filtered_data['Сумма операции'].sum()}")

        logger.info(f"Отчёт готов: проанализировано {len(filtered_data)} транзакций")
        return response

    except Exception as e:
        logger.error(f"Ошибка в отчёте spending_by_weekday: {e}")
        return {"error": str(e), "report_name": "spending_by_weekday"}


# 4. Функция отчёта "Траты в рабочий/выходной день"
@save_report_to_file()
def spending_by_workday(transactions: pd.DataFrame, date: Optional[str] = None) -> dict:
    """
    Отчёт "Траты в рабочий/выходной день".

    Рассчитывает средние траты в рабочие и выходные дни за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакцииями
        date: Дата отсчёта (формат 'YYYY-MM-DD'). Если None - текущая дата.

    Returns:
        Словарь с анализом трат в рабочие/выходные дни
    """
    logger.info("Старт отчёта 'Траты в рабочий/выходной день'")

    try:
        # Определяем дату отсчёта
        if date is None:
            reference_date = datetime.now()
        else:
            reference_date = parse_date_string(date)

        # Вычисляем дату 3 месяца назад
        three_months_ago = reference_date - timedelta(days=90)

        # Преобразуем даты в DataFrame ← ИСПРАВЛЕНИЕ ТУТ!
        transactions["Дата операции"] = pd.to_datetime(
            transactions["Дата операции"], format="mixed"  # ← НОВЫЙ pandas!
        )

        # Удаляем строки с невалидными датами (если есть)
        transactions["Дата операции"] = pd.to_datetime(transactions["Дата операции"], format="mixed")
        # Фильтруем по периоду и положительным суммам (расходы)
        mask = (
            (transactions["Дата операции"] >= three_months_ago)
            & (transactions["Дата операции"] <= reference_date)
            & (transactions["Сумма операции"] > 0)
        )

        filtered_data = transactions[mask].copy()

        if len(filtered_data) == 0:
            return {
                "report_name": "spending_by_workday",
                "period_start": three_months_ago.strftime("%Y-%m-%d"),
                "period_end": reference_date.strftime("%Y-%m-%d"),
                "message": "Нет данных за указанный период",
                "workday_stats": {},
            }

        # Определяем рабочие (0-4 = пн-пт) и выходные (5-6 = сб  вс)
        filtered_data["День недели"] = filtered_data["Дата операции"].dt.dayofweek
        filtered_data["Тип дня"] = filtered_data["День недели"].apply(
            lambda x: "Рабочий день" if x < 5 else "Выходной день"
        )

        # Группируем по типу дня
        workday_stats = {}

        for day_type in ["Рабочий день", "Выходной день"]:
            day_data = filtered_data[filtered_data["Тип дня"] == day_type]

            if len(day_data) > 0:
                total = day_data["Сумма операции"].sum()
                avg = total / len(day_data)
                workday_stats[day_type] = {
                    "total_spent": round(float(total), 2),
                    "transaction_count": int(len(day_data)),
                    "average_spent": round(float(avg), 2),
                    "days_count": 65 if day_type == "Рабочий день" else 25,  # примерные значения
                }
            else:
                workday_stats[day_type] = {
                    "total_spent": 0.0,
                    "transaction_count": 0,
                    "average_spent": 0.0,
                    "days_count": 65 if day_type == "Рабочий день" else 25,
                }

        # Формируем ответ
        response = {
            "report_name": "spending_by_workday",
            "period_start": three_months_ago.strftime("%Y-%m-%d"),
            "period_end": reference_date.strftime("%Y-%m-%d"),
            "total_days_in_period": 90,
            "total_transactions": int(len(filtered_data)),
            "total_spent": round(float(filtered_data["Сумма операции"].sum()), 2),
            "workday_stats": workday_stats,
            "insights": {
                "difference_absolute": round(
                    workday_stats["Рабочий день"]["average_spent"] - workday_stats["Выходной день"]["average_spent"], 2
                ),
                "difference_percent": round(
                    (
                        (
                            workday_stats["Рабочий день"]["average_spent"]
                            / workday_stats["Выходной день"]["average_spent"]
                            * 100
                        )
                        if workday_stats["Выходной день"]["average_spent"] > 0
                        else 0
                    ),
                    2,
                ),
            },
        }

        logger.info(f"Отчёт готов: {len(filtered_data)} транзакций проанализировано")
        return response

    except Exception as e:
        logger.error(f"Ошибка в отчёте spending_by_workday: {e}")
        return {"error": str(e), "report_name": "spending_by_workday"}
