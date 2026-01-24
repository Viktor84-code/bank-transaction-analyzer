"""
Модуль services.py для реализации сервисов анализа транзакций.
"""

import json
import logging
from typing import Any, Dict, List


def simple_search(query: str, transactions: List[Dict[str, Any]]) -> str:
    """
    Сервис "Простой поиск".

    Ищет транзакции, содержащие запрос в описании или категории.

    Args:
        query: Строка для поиска
        transactions: Список словарей с транзакциями

    Returns:
        JSON-строка с результатами поиска
    """
    logger = logging.getLogger(__name__)
    logger.info(f"Запуск простого поиска с запросом: '{query}'")

    try:
        # Проверка входных данных
        if transactions is None:  # ← ОСОБАЯ ПРОВЕРКА ДЛЯ None
            logger.warning("Список транзакций не предоставлен (None)")
            return json.dumps(
                {"query": query, "results_count": 0, "results": [], "error": "Список транзакций не предоставлен"},
                ensure_ascii=False,
            )

        if not query or not transactions:  # Пустые но не None
            logger.warning("Пустой запрос или список транзакций")
            return json.dumps({"query": query, "results_count": 0, "results": []}, ensure_ascii=False)

        # ⬇⬇⬇ ОСНОВНАЯ ЛОГИКА (которой нет!) ⬇⬇⬇
        # Фильтрация транзакций по запросу (без учета регистра)
        results = []
        query_lower = query.lower()

        for transaction in transactions:
            # Безопасное получение полей
            description = str(transaction.get("Описание", "")).lower()
            category = str(transaction.get("Категория", "")).lower()

            if query_lower in description or query_lower in category:
                results.append(transaction)

        logger.info(f"Найдено транзакций: {len(results)}")

        # Формирование JSON ответа
        response = {"query": query, "results_count": len(results), "results": results}

        return json.dumps(response, ensure_ascii=False, indent=2)
        # ⬆⬆⬆ КОНЕЦ ОСНОВНОЙ ЛОГИКИ ⬆⬆⬆

    except Exception as e:
        logger.error(f"Ошибка в simple_search: {e}")
        error_response = {"error": str(e), "query": query, "results_count": 0, "results": []}
        return json.dumps(error_response, ensure_ascii=False, indent=2)


def search_by_phone(transactions: List[Dict[str, Any]]) -> str:
    """
    Сервис "Поиск по телефонным номерам".

    Ищет транзакции, содержащие в описании мобильные номера.

    Args:
        transactions: Список словарей с транзакциями

    Returns:
        JSON-строка с результатами поиска
    """
    import re

    logger = logging.getLogger(__name__)
    logger.info("Запуск поиска по телефонным номерам")

    try:
        # Паттерн для мобильных номеров России
        phone_pattern = r"\+7\s?\(?\d{3}\)?\s?\d{3}[- ]?\d{2}[- ]?\d{2}"

        results = []
        for transaction in transactions:
            description = str(transaction.get("Описание", ""))
            if re.search(phone_pattern, description):
                results.append(transaction)

        logger.info(f"Найдено транзакций с номерами: {len(results)}")

        response = {"service": "phone_search", "results_count": len(results), "results": results}

        return json.dumps(response, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Ошибка в search_by_phone: {e}")
        error_response = {"error": str(e), "results_count": 0, "results": []}
        return json.dumps(error_response, ensure_ascii=False, indent=2)


def profitable_cashback_categories(data: List[Dict], year: int, month: int) -> str:
    """
    Сервис "Выгодные категории повышенного кешбэка".

    Анализирует, сколько кешбэка можно заработать по категориям в указанном месяце.

    Args:
        data: Список словарей с транзакциями
        year: Год для анализа
        month: Месяц для анализа (1-12)

    Returns:
        JSON с анализом кешбэка по категориям
    """
    import json
    import logging
    from datetime import datetime

    logger = logging.getLogger(__name__)
    logger.info(f"Анализ кешбэка за {year}-{month:02d}")

    try:
        if not data:
            return json.dumps(
                {"year": year, "month": month, "categories": {}, "error": "Нет данных для анализа"}, ensure_ascii=False
            )

        # Словарь для накопления кешбэка по категориям
        cashback_by_category: Dict[str, float] = {}

        for transaction in data:
            # Проверяем что транзакция в нужном месяце
            date_str = transaction.get("Дата операции", "")
            try:
                trans_date = datetime.strptime(date_str, "%Y-%m-%d")
                if trans_date.year != year or trans_date.month != month:
                    continue
            except (ValueError, KeyError, TypeError):
                continue  # Пропускаем транзакции с неверной датой

            # Получаем категорию и сумму
            category = transaction.get("Категория", "Неизвестно")
            amount = float(transaction.get("Сумма операции", 0))

            # Кешбэк: 1% от суммы (1 рубль на каждые 100 рублей)
            if amount > 0:  # Только расходы
                cashback = amount * 0.01
                cashback_by_category[category] = cashback_by_category.get(category, 0) + cashback

        # Сортируем по убыванию кешбэка
        sorted_categories = dict(sorted(cashback_by_category.items(), key=lambda x: x[1], reverse=True))

        # Округляем значения
        for category in sorted_categories:
            sorted_categories[category] = round(sorted_categories[category], 2)

        response = {
            "year": year,
            "month": month,
            "categories": sorted_categories,
            "total_cashback": round(sum(sorted_categories.values()), 2),
        }

        logger.info(f"Проанализировано {len(data)} транзакций, найдено {len(sorted_categories)} категорий")

        return json.dumps(response, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Ошибка в profitable_cashback_categories: {e}")
        return json.dumps({"error": str(e), "year": year, "month": month, "categories": {}}, ensure_ascii=False)


def investment_bank(month: str, transactions: List[Dict[str, Any]], limit: int) -> float:
    """
    Сервис "Инвесткопилка".
    Рассчитывает сумму, которую удалось бы отложить в «Инвесткопилку»
    через округление трат до указанного предела.
    """
    import json
    import logging
    from datetime import datetime

    logger = logging.getLogger(__name__)
    logger.info(f"Расчёт инвесткопилки за {month} с лимитом {limit}₽")

    # JSON логирование (для критерия)
    params_json = json.dumps(
        {"month": month, "limit": limit, "transactions_count": len(transactions)}, ensure_ascii=False
    )
    logger.debug(f"Параметры: {params_json}")

    try:
        if not transactions:
            return 0.0

        total_investment = 0.0
        processed_count = 0

        for transaction in transactions:
            # Получаем сумму
            amount: float = float(transaction.get("Сумма операции", 0))

            # Только расходы (положительные суммы)
            if amount <= 0:
                continue

            # Получаем дату как строку
            date_str = str(transaction.get("Дата операции", ""))

            # Простая проверка месяца
            if not date_str.startswith(month):
                continue

            # Простое округление
            remainder = amount % limit
            if remainder == 0:
                rounding = limit  # Если уже кратно лимиту - округляем до следующего
            else:
                rounding = limit - remainder

            total_investment += rounding
            processed_count += 1

        # JSON логирование результата
        result_json = json.dumps(
            {"investment_amount": round(total_investment, 2), "processed_count": processed_count}, ensure_ascii=False
        )
        logger.info(f"Результат: {result_json}")

        logger.info(f"Итоговая сумма инвесткопилки: {total_investment:.2f}₽")
        return round(total_investment, 2)

    except Exception as e:
        logger.error(f"Ошибка в investment_bank: {e}")
        return 0.0


def search_by_person_transfers(transactions: List[Dict[str, Any]]) -> str:
    """
    Сервис "Поиск переводов физическим лицам".

    Ищет транзакции, которые относятся к переводам физлицам.

    Args:
        transactions: Список словарей с транзакциями

    Returns:
        JSON-строка с результатами поиска
    """
    import json
    import logging
    import re

    logger = logging.getLogger(__name__)
    logger.info("Запуск поиска переводов физическим лицам")

    try:
        results = []

        for transaction in transactions:
            category = transaction.get("Категория", "")
            description = transaction.get("Описание", "")

            # Проверяем что это переводы
            if category != "Переводы":
                continue

            # Ищем шаблон "Имя Ф." (например: "Валерий А.", "Сергей З.")
            # Русские имена + точка после первой буквы фамилии
            pattern = r"^[А-ЯЁ][а-яё]+ [А-ЯЁ]\.$"
            if re.search(pattern, description):
                results.append(transaction)

        logger.info(f"Найдено переводов физлицам: {len(results)}")

        response = {"service": "person_transfers_search", "results_count": len(results), "results": results}

        return json.dumps(response, ensure_ascii=False, indent=2)

    except (ValueError, KeyError, TypeError, re.error) as e:  # ← КОНКРЕТНЫЕ ИСКЛЮЧЕНИЯ
        logger.error(f"Ошибка в search_by_person_transfers: {e}")
        error_response = {"error": str(e), "results_count": 0, "results": []}
        return json.dumps(error_response, ensure_ascii=False, indent=2)
