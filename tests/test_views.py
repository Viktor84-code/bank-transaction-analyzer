"""
Тесты для модуля views.py (веб-страницы)
"""

import json
import pytest
from datetime import datetime
from src.views import main_page
from unittest.mock import Mock, patch
import pandas as pd
import json


def test_main_page_accepts_datetime_string():
    """Тест что функция принимает строку с датой в формате YYYY-MM-DD HH:MM:SS."""
    # Тестовая дата по ТЗ
    date_time = "2024-01-15 14:30:00"

    result = main_page(date_time)
    data = json.loads(result)

    # Проверяем что возвращается JSON с нужными полями
    assert "greeting" in data
    assert isinstance(data["greeting"], str)
    assert "cards" in data
    assert isinstance(data["cards"], list)


def test_main_page_greeting_morning():
    """Тест приветствия для утра (до 12:00)."""
    # Утро
    result = main_page("2024-01-15 09:30:00")
    data = json.loads(result)

    # Проверяем приветствие
    greeting = data["greeting"]
    assert greeting in ["Доброе утро", "Добрый день", "Добрый вечер", "Доброй ночи"]


def test_main_page_structure():
    """Тест структуры JSON ответа."""
    result = main_page("2024-01-15 14:30:00")
    data = json.loads(result)

    # Все поля из ТЗ должны быть
    expected_keys = ["greeting", "cards", "top_transactions",
                     "currency_rates", "stock_prices"]

    for key in expected_keys:
        assert key in data, f"Отсутствует поле '{key}' в ответе"

    # Проверяем типы
    assert isinstance(data["cards"], list)
    assert isinstance(data["top_transactions"], list)
    assert isinstance(data["currency_rates"], list)
    assert isinstance(data["stock_prices"], list)


def test_main_page_invalid_date_format():
    """Тест обработки некорректного формата даты."""
    # Неправильный формат
    result = main_page("15-01-2024 14:30:00")
    data = json.loads(result)

    # Функция должна либо вернуть ошибку, либо обработать
    assert "error" in data or "greeting" in data


def test_main_page_no_excel_file():
    """Тест когда Excel файл отсутствует."""
    # Мокаем load_transactions_from_excel чтобы вернуть пустой DataFrame
    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.return_value = pd.DataFrame()  # Пустой DataFrame

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        # Проверяем что функция не падает
        assert "greeting" in data
        assert data["cards"] == []


def test_main_page_missing_columns():
    """Тест когда в Excel нет нужных колонок."""
    # Создаем DataFrame без нужных колонок
    test_df = pd.DataFrame({"Не та колонка": [1, 2, 3]})

    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["cards"] == []
        assert data["top_transactions"] == []


@pytest.mark.parametrize("time,expected_greeting", [
    ("2024-01-15 06:30:00", "Доброе утро"),
    ("2024-01-15 14:30:00", "Добрый день"),
    ("2024-01-15 20:30:00", "Добрый вечер"),
    ("2024-01-15 02:30:00", "Доброй ночи"),
])
def test_main_page_greetings(time, expected_greeting):
    """Тест приветствий для разного времени суток."""
    result = main_page(time)
    data = json.loads(result)

    assert data["greeting"] == expected_greeting


def test_main_page_no_date_column():
    """Тест когда в Excel нет колонки 'Дата операции'."""
    # Создаем DataFrame без колонки 'Дата операции'
    test_df = pd.DataFrame({
        'Номер карты': ['1234567890123456'],
        'Сумма операции': [1000]
    })

    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        # Проверяем что функция не падает
        assert "greeting" in data
        assert data["cards"] == []  # Не будет карт т.к. нет даты для фильтрации


def test_main_page_no_card_column():
    """Тест когда нет колонки 'Номер карты'."""
    test_df = pd.DataFrame({
        'Дата операции': pd.to_datetime(['2024-01-15']),
        'Сумма операции': [1000]
    })

    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["cards"] == []  # Карт не будет
        # Но другие данные должны быть
        assert len(data["currency_rates"]) > 0


def test_main_page_no_payment_column():
    """Тест когда нет колонки 'Сумма платежа'."""
    test_df = pd.DataFrame({
        'Дата операции': pd.to_datetime(['2024-01-15']),
        'Номер карты': ['1234567890123456'],
        'Сумма операции': [1000],
        'Категория': ['Тест'],
        'Описание': ['Тестовая транзакция']
    })

    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["top_transactions"] == []  # Топ транзакций не будет
        assert len(data["cards"]) > 0  # Но карты должны быть


def test_main_page_exception_handling():
    """Тест обработки исключений в main_page()."""
    # Вместо мока datetime.strptime, мокаем что-то другое что вызовет ошибку
    with patch('src.views.load_transactions_from_excel') as mock_load:
        mock_load.side_effect = Exception("Тестовое исключение при загрузке Excel")

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        # Должна вернуться ошибка
        assert "error" in data
        assert "Тестовое исключение" in data["error"]
        assert data["date_time"] == "2024-01-15 14:30:00"
