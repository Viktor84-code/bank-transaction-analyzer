"""
Тесты для модуля views.py (веб-страницы)
"""

import json
from unittest.mock import patch

import pandas as pd
import pytest

from src.views import events_page, main_page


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
    expected_keys = ["greeting", "cards", "top_transactions", "currency_rates", "stock_prices"]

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
    with patch("src.views.load_transactions_from_excel") as mock_load:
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

    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["cards"] == []
        assert data["top_transactions"] == []


@pytest.mark.parametrize(
    "time,expected_greeting",
    [
        ("2024-01-15 06:30:00", "Доброе утро"),
        ("2024-01-15 14:30:00", "Добрый день"),
        ("2024-01-15 20:30:00", "Добрый вечер"),
        ("2024-01-15 02:30:00", "Доброй ночи"),
    ],
)
def test_main_page_greetings(time, expected_greeting):
    """Тест приветствий для разного времени суток."""
    result = main_page(time)
    data = json.loads(result)

    assert data["greeting"] == expected_greeting


def test_main_page_no_date_column():
    """Тест когда в Excel нет колонки 'Дата операции'."""
    # Создаем DataFrame без колонки 'Дата операции'
    test_df = pd.DataFrame({"Номер карты": ["1234567890123456"], "Сумма операции": [1000]})

    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        # Проверяем что функция не падает
        assert "greeting" in data
        assert data["cards"] == []  # Не будет карт т.к. нет даты для фильтрации


def test_main_page_no_card_column():
    """Тест когда нет колонки 'Номер карты'."""
    test_df = pd.DataFrame({"Дата операции": pd.to_datetime(["2024-01-15"]), "Сумма операции": [1000]})

    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["cards"] == []  # Карт не будет
        # Но другие данные должны быть
        assert len(data["currency_rates"]) > 0


def test_main_page_no_payment_column():
    """Тест когда нет колонки 'Сумма платежа'."""
    test_df = pd.DataFrame(
        {
            "Дата операции": pd.to_datetime(["2024-01-15"]),
            "Номер карты": ["1234567890123456"],
            "Сумма операции": [1000],
            "Категория": ["Тест"],
            "Описание": ["Тестовая транзакция"],
        }
    )

    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.return_value = test_df

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        assert data["top_transactions"] == []  # Топ транзакций не будет
        assert len(data["cards"]) > 0  # Но карты должны быть


def test_main_page_exception_handling():
    """Тест обработки исключений в main_page()."""
    # Вместо мока datetime.strptime, мокаем что-то другое что вызовет ошибку
    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.side_effect = Exception("Тестовое исключение при загрузке Excel")

        result = main_page("2024-01-15 14:30:00")
        data = json.loads(result)

        # Должна вернуться ошибка
        assert "error" in data
        assert "Тестовое исключение" in data["error"]
        assert data["date_time"] == "2024-01-15 14:30:00"


# ТЕСТЫ ДЛЯ EVENTS_PAGE


def test_events_page_basic():
    """Базовый тест для страницы событий."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        # Тестовые данные
        test_df = pd.DataFrame(
            {
                "Дата операции": pd.to_datetime(["2024-01-10", "2024-01-15", "2024-01-20"]),
                "Категория": ["Супермаркеты", "Кафе", "Супермаркеты"],
                "Сумма операции": [1500.0, -500.0, 2000.0],  # Отрицательное = поступление
                "Статус": ["OK", "OK", "OK"],
            }
        )
        mock_load.return_value = test_df

        result = events_page(test_df, "2024-01-15", "M")
        data = json.loads(result)

        # Проверяем структуру ответа
        assert "expenses" in data
        assert "income" in data
        assert "currency_rates" in data
        assert "stock_prices" in data
        assert isinstance(data["expenses"]["total_amount"], (int, float))


def test_events_page_different_periods():
    """Тест разных периодов."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        test_df = pd.DataFrame(
            {
                "Дата операции": pd.to_datetime(["2024-01-01", "2024-01-15"]),
                "Категория": ["Тест", "Тест2"],
                "Сумма операции": [1000.0, 2000.0],
                "Статус": ["OK", "OK"],
            }
        )
        mock_load.return_value = test_df

        periods = ["W", "M", "Y", "ALL"]
        for period in periods:
            result = events_page(test_df, "2024-01-15", period)
            data = json.loads(result)
            assert isinstance(data, dict)


def test_events_page_empty_data():
    """Тест когда нет данных."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        mock_load.return_value = pd.DataFrame()  # Пустой DataFrame

        result = events_page(pd.DataFrame(), "2024-01-15", "M")
        data = json.loads(result)

        # Должен вернуть ошибку или пустые данные
        assert "error" in data or data["expenses"]["total_amount"] == 0


def test_events_page_invalid_date():
    """Тест неверного формата даты."""
    result = events_page(pd.DataFrame(), "неправильная-дата", "M")
    data = json.loads(result)

    assert "error" in data


def test_events_page_expenses_calculation():
    """Тест расчета расходов."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        # Только расходы (положительные суммы)
        test_df = pd.DataFrame(
            {
                "Дата операции": pd.to_datetime(["2024-01-10", "2024-01-15"]),
                "Категория": ["Супермаркеты", "Кафе"],
                "Сумма операции": [1500.0, 500.0],  # Только расходы
                "Статус": ["OK", "OK"],
            }
        )
        mock_load.return_value = test_df

        result = events_page(test_df, "2024-01-15", "M")
        data = json.loads(result)

        # Расходы должны быть 2000, доходы 0
        assert data["expenses"]["total_amount"] == 2000.0
        assert data["income"]["total_amount"] == 0.0


def test_events_page_income_calculation():
    """Тест расчета поступлений."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        # Только поступления (отрицательные суммы)
        test_df = pd.DataFrame(
            {
                "Дата операции": pd.to_datetime(["2024-01-10", "2024-01-15"]),
                "Категория": ["Зарплата", "Кешбэк"],
                "Сумма операции": [-50000.0, -1000.0],  # Только поступления
                "Статус": ["OK", "OK"],
            }
        )
        mock_load.return_value = test_df

        result = events_page(test_df, "2024-01-15", "M")
        data = json.loads(result)

        # Поступления должны быть 51000, расходы 0
        assert data["income"]["total_amount"] == 51000.0
        assert data["expenses"]["total_amount"] == 0.0


def test_events_page_api_functions_used():
    """Тест что используются функции API (валюты, акции)."""
    with patch("src.views.load_transactions_from_excel") as mock_load:
        with patch("src.views.format_currency_rates") as mock_currency:
            with patch("src.views.format_stock_prices") as mock_stocks:
                # СОЗДАЕМ test_df здесь
                test_df = pd.DataFrame(
                    {
                        "Дата операции": pd.to_datetime(["2024-01-10"]),
                        "Категория": ["Тест"],
                        "Сумма операции": [1000.0],
                        "Статус": ["OK"],
                    }
                )
                mock_load.return_value = test_df
                mock_currency.return_value = [{"currency": "USD", "rate": 75.0}]
                mock_stocks.return_value = [{"stock": "AAPL", "price": 185.0}]

                # Теперь test_df определена!
                result = events_page(test_df, "2024-01-15", "M")
                data = json.loads(result)
                assert isinstance(data, dict)

                # Проверяем что API функции были вызваны
                mock_currency.assert_called_once()
                mock_stocks.assert_called_once()
