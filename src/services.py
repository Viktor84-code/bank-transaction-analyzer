"""
Модуль services.py для реализации сервисов анализа транзакций.
"""

import json
import logging
from typing import List, Dict, Any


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
            return json.dumps({
                "query": query,
                "results_count": 0,
                "results": [],
                "error": "Список транзакций не предоставлен"
            }, ensure_ascii=False)

        if not query or not transactions:  # Пустые но не None
            logger.warning("Пустой запрос или список транзакций")
            return json.dumps({
                "query": query,
                "results_count": 0,
                "results": []
            }, ensure_ascii=False)

        # ⬇⬇⬇ ОСНОВНАЯ ЛОГИКА (которой нет!) ⬇⬇⬇
        # Фильтрация транзакций по запросу (без учета регистра)
        results = []
        query_lower = query.lower()

        for transaction in transactions:
            # Безопасное получение полей
            description = str(transaction.get('Описание', '')).lower()
            category = str(transaction.get('Категория', '')).lower()

            if query_lower in description or query_lower in category:
                results.append(transaction)

        logger.info(f"Найдено транзакций: {len(results)}")

        # Формирование JSON ответа
        response = {
            "query": query,
            "results_count": len(results),
            "results": results
        }

        return json.dumps(response, ensure_ascii=False, indent=2)
        # ⬆⬆⬆ КОНЕЦ ОСНОВНОЙ ЛОГИКИ ⬆⬆⬆

    except Exception as e:
        logger.error(f"Ошибка в simple_search: {e}")
        error_response = {
            "error": str(e),
            "query": query,
            "results_count": 0,
            "results": []
        }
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
        phone_pattern = r'\+7\s?\(?\d{3}\)?\s?\d{3}[- ]?\d{2}[- ]?\d{2}'

        results = []
        for transaction in transactions:
            description = str(transaction.get('Описание', ''))
            if re.search(phone_pattern, description):
                results.append(transaction)

        logger.info(f"Найдено транзакций с номерами: {len(results)}")

        response = {
            "service": "phone_search",
            "results_count": len(results),
            "results": results
        }

        return json.dumps(response, ensure_ascii=False, indent=2)

    except Exception as e:
        logger.error(f"Ошибка в search_by_phone: {e}")
        error_response = {
            "error": str(e),
            "results_count": 0,
            "results": []
        }
        return json.dumps(error_response, ensure_ascii=False, indent=2)
