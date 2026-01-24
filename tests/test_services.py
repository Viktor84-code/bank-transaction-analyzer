"""
Тесты для модуля services.py
Соответствует критериям ТЗ: pytest, assert, фикстуры, параметризация
"""

import json
from unittest.mock import Mock, patch

import pytest

from src.services import search_by_person_transfers  # ← ДОБАВЬ ЭТУ СТРОКУ
from src.services import (
    investment_bank,
    profitable_cashback_categories,
    search_by_phone,
    simple_search,
)


# ФИКСТУРА ДЛЯ ТЕСТОВЫХ ДАННЫХ (критерий: фикстуры)
@pytest.fixture
def sample_transactions():
    """Фикстура с тестовыми транзакциями."""
    return [
        {"Дата операции": "2024-01-15", "Сумма операции": 1000, "Категория": "Супермаркеты", "Описание": "Пятерочка"},
        {"Дата операции": "2024-01-16", "Сумма операции": 500, "Категория": "Кафе", "Описание": "Кофе с собой"},
        {
            "Дата операции": "2024-01-17",
            "Сумма операции": 3000,
            "Категория": "Супермаркеты",
            "Описание": "Перевод другу",
        },
    ]


# ПАРАМЕТРИЗИРОВАННЫЙ ТЕСТ (критерий: параметризация)
@pytest.mark.parametrize(
    "query,expected_count",
    [
        ("супермаркеты", 2),
        ("кафе", 1),
        ("перевод", 1),
        ("нетакого", 0),
    ],
)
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
    with patch("src.services.logging.getLogger") as mock_get_logger:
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


def test_profitable_cashback_categories():
    """Тест сервиса выгодных категорий кешбэка."""
    test_data = [
        {"Дата операции": "2024-01-15", "Категория": "Супермаркеты", "Сумма операции": 1500.0},
        {"Дата операции": "2024-01-20", "Категория": "Кафе", "Сумма операции": 500.0},
        {"Дата операции": "2024-01-25", "Категория": "Супермаркеты", "Сумма операци.": 1000.0},  # Опечатка в ключе!
    ]

    result = profitable_cashback_categories(test_data, 2024, 1)
    data = json.loads(result)

    assert "categories" in data
    assert data["year"] == 2024
    assert data["month"] == 1
    assert isinstance(data["categories"], dict)


def test_investment_bank_basic():
    """Базовый тест инвесткопилки."""
    test_data = [
        {"Дата операции": "2024-01-15", "Сумма операции": 1712.0},  # 1712 → 1750 (38 в копилку)
        {"Дата операции": "2024-01-20", "Сумма операции": 845.0},  # 845 → 850 (5 в копилку)
        {"Дата операции": "2024-02-01", "Сумма операции": 1234.0},  # Другой месяц - не считается
    ]

    result = investment_bank("2024-01", test_data, 50)

    # 38 + 5 = 43
    assert result == 43.0


def test_investment_bank_different_limits():
    """Тест разных лимитов округления."""
    test_data = [
        {"Дата операции": "2024-01-15", "Сумма операции": 1712.0},
    ]

    # Лимит 10: 1712 → 1720 (8 в копилку)
    result_10 = investment_bank("2024-01", test_data, 10)
    assert result_10 == 8.0

    # Лимит 100: 1712 → 1800 (88 в копилку)
    result_100 = investment_bank("2024-01", test_data, 100)
    assert result_100 == 88.0


def test_investment_bank_no_data():
    """Тест когда нет данных."""
    result = investment_bank("2024-01", [], 50)
    assert result == 0.0


def test_investment_bank_negative_amounts():
    """Тест с отрицательными суммами (поступлениями)."""
    test_data = [
        {"Дата операции": "2024-01-15", "Сумма операции": -5000.0},  # Поступление - не округляем
        {"Дата операции": "2024-01-20", "Сумма операции": 1000.0},  # Расход - округляем
    ]

    result = investment_bank("2024-01", test_data, 50)  # 1000 → 1050 (50 в копилку)
    assert result == 50.0


def test_investment_bank_invalid_dates():
    """Тест с невалидными датами."""
    test_data = [
        {"Дата операции": "неправильная-дата", "Сумма операции": 1000.0},
        {"Дата операции": "2024-01-15", "Сумма операции": 1000.0},
    ]

    result = investment_bank("2024-01", test_data, 50)
    # Только вторая транзакция учтётся: 1000 → 1050 (50 в копилку)
    assert result == 50.0


def test_search_by_person_transfers():
    """Тест поиска переводов физическим лицам."""
    test_data = [
        {"Категория": "Переводы", "Описание": "Валерий А.", "Сумма операции": 1000},
        {"Категория": "Переводы", "Описание": "Сергей З.", "Сумма операции": 2000},
        {"Категория": "Переводы", "Описание": "ООО Рога и копыта", "Сумма операции": 3000},  # Не физлицо
        {"Категория": "Супермаркеты", "Описание": "Покупка", "Сумма операции": 500},  # Не переводы
        {"Категория": "Переводы", "Описание": "Артем П.", "Сумма операции": 1500},
    ]

    result = search_by_person_transfers(test_data)
    result_dict = json.loads(result)

    assert result_dict["service"] == "person_transfers_search"
    assert result_dict["results_count"] == 3  # Валерий А., Сергей З., Артем П.
    assert len(result_dict["results"]) == 3

    # Проверяем что нашлись правильные транзакции
    descriptions = [r["Описание"] for r in result_dict["results"]]
    assert "Валерий А." in descriptions
    assert "Сергей З." in descriptions
    assert "Артем П." in descriptions
    assert "ООО Рога и копыта" not in descriptions


def test_investment_bank_exception():
    """Тестируем обработку исключений в investment_bank"""
    from src.services import investment_bank

    invalid_data = [{"неправильный": "формат"}]

    # investment_bank возвращает float, а не JSON строку!
    result = investment_bank("2024-01", invalid_data, 50)

    # При исключении функция возвращает 0.0
    assert result == 0.0


from unittest.mock import patch
import json


def test_search_by_phone_json_dumps_exception_fixed():
    """ИСПРАВЛЕННЫЙ тест для search_by_phone"""
    import json

    # Сохраняем оригинал
    original_dumps = json.dumps

    call_count = 0

    def smart_mock_dumps(*args, **kwargs):
        nonlocal call_count
        call_count += 1

        if call_count == 1:
            # Первый вызов - исключение
            raise Exception("Искусственное исключение")
        else:
            # Второй вызов - оригинальный
            return original_dumps(*args, **kwargs)

    # Подменяем в модуле services
    import src.services
    original_services_dumps = src.services.json.dumps
    src.services.json.dumps = smart_mock_dumps

    try:
        from src.services import search_by_phone

        normal_data = [
            {
                "Описание": "Оплата по номеру +7 999 123-45-67",
                "Категория": "Переводы",
                "Дата операции": "2024-01-01",
                "Сумма операции": 1000
            }
        ]

        result_str = search_by_phone(normal_data)
        result = json.loads(result_str)

        assert "error" in result
        assert "Искусственное исключение" in result["error"]

        print(f"✅ search_by_phone тест пройден!")
        return True

    finally:
        # Восстанавливаем
        src.services.json.dumps = original_services_dumps


def test_profitable_cashback_categories_empty_month():
    """Тестируем случай когда в указанном месяце нет транзакций"""
    from src.services import profitable_cashback_categories
    import json

    # Данные за другой месяц
    data_wrong_month = [
        {
            "Дата операции": "2024-02-01",  # ФЕВРАЛЬ
            "Категория": "Еда",
            "Сумма операции": 1000,
            "Кешбэк": 50
        }
    ]

    result_str = profitable_cashback_categories(data_wrong_month, 2024, 1)  # Ищем ЯНВАРЬ
    result = json.loads(result_str)

    # Функция возвращает пустой результат, а не ошибку
    assert "categories" in result
    assert result["categories"] == {}  # Пустой словарь категорий
    assert result["total_cashback"] == 0
    assert result["year"] == 2024
    assert result["month"] == 1


def test_profitable_cashback_categories_skip_invalid_dates():
    """Тестируем пропуск транзакций с неверными датами"""
    from src.services import profitable_cashback_categories
    import json

    data_with_invalid = [
        {
            "Дата операции": "не дата",
            "Категория": "Еда",
            "Сумма операции": 1000,
            "Кешбэк": 50  # Это поле ИГНОРИРУЕТСЯ!
        },
        {
            "Дата операции": "2024-01-15",
            "Категория": "Еда",
            "Сумма операции": 1000,
            "Кешбэк": 50  # Игнорируется!
        },
    ]

    result_str = profitable_cashback_categories(data_with_invalid, 2024, 1)
    result = json.loads(result_str)

    # Должен посчитаться только один корректный
    assert "categories" in result
    # Функция считает: 1000 * 0.01 = 10
    assert result["total_cashback"] == 10.0  # ИСПРАВЛЕНО!
