"""
Тесты для модуля services.py
Соответствует критериям ТЗ: pytest, assert, фикстуры, параметризация
"""

import json
import pytest
from unittest.mock import Mock, patch
from src.services import simple_search, search_by_phone


# ФИКСТУРА ДЛЯ ТЕСТОВЫХ ДАННЫХ (критерий: фикстуры)
@pytest.fixture
def sample_transactions():
    """Фикстура с тестовыми транзакциями."""
    return [
        {
            "Дата операции": "2024-01-15",
            "Сумма операции": 1000,
            "Категория": "Супермаркеты",
            "Описание": "Пятерочка"
        },
        {
            "Дата операции": "2024-01-16",
            "Сумма операции": 500,
            "Категория": "Кафе",
            "Описание": "Кофе с собой"
        },
        {
            "Дата операции": "2024-01-17",
            "Сумма операции": 3000,
            "Категория": "Супермаркеты",
            "Описание": "Перевод другу"
        },
    ]


# ПАРАМЕТРИЗИРОВАННЫЙ ТЕСТ (критерий: параметризация)
@pytest.mark.parametrize("query,expected_count", [
    ("супермаркеты", 2),
    ("кафе", 1),
    ("перевод", 1),
    ("нетакого", 0),
])
def test_simple_search_parametrized(sample_transactions, query, expected_count):
    """Параметризованный тест простого поиска."""
    result = simple_search(query, sample_transactions)
    data = json.loads(result)

    assert data["query"] == query
    assert data["results_count"] == expected_count


def test_simple_search_with_mock():
    """Тест с использованием Mock."""
    transactions = [{"Категория": "Супермаркеты", "Описание": "Тест"}]

    # Патчим КОНКРЕТНО getLogger в модуле src.services
    with patch('src.services.logging.getLogger') as mock_get_logger:
        mock_logger = Mock()
        mock_logger.info = Mock()
        mock_get_logger.return_value = mock_logger

        result = simple_search("супермаркеты", transactions)
        data = json.loads(result)

        assert data["results_count"] == 1
        # Теперь проверка сработает!
        mock_logger.info.assert_called()


# ТЕСТ ПОИСКА ПО ТЕЛЕФОНАМ
def test_search_by_phone():
    """Тест поиска по телефонным номерам."""
    transactions = [
        {"Описание": "Оплата связи"},
        {"Описание": "МТС +7 (921) 123-45-67"},
        {"Описание": "Тинькофф Мобайл +7 995 555-55-55"},
        {"Описание": "Яндекс.Такси"},
    ]

    result = search_by_phone(transactions)
    data = json.loads(result)

    assert data["service"] == "phone_search"
    assert data["results_count"] == 2


# ТЕСТ ПУСТЫХ ДАННЫХ
def test_simple_search_empty():
    """Тест с пустыми входными данными."""
    result = simple_search("", [])
    data = json.loads(result)

    assert data["results_count"] == 0
    assert data["query"] == ""


# ТЕСТ ОШИБОК
def test_simple_search_error_handling():
    """Тест обработки ошибок."""
    # Передаем некорректные данные
    result = simple_search("тест", None)
    data = json.loads(result)

    assert "error" in data
    assert data["results_count"] == 0


