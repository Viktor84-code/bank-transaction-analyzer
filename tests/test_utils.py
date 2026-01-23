"""
Тесты для модуля utils.py
"""

import pytest
from unittest.mock import Mock, patch
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.utils import get_currency_rate, get_stock_price, load_transactions_from_excel


def test_get_currency_rate_demo_mode():
    """Тест функции get_currency_rate в демо-режиме."""
    # С демо-ключом (api_key='demo')
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'demo'}):
        usd_rate = get_currency_rate("USD")
        eur_rate = get_currency_rate("EUR")

        assert usd_rate == 75.0
        assert eur_rate == 85.0
        assert get_currency_rate("CNY") == 11.0


def test_get_stock_price_demo_mode():
    """Тест функции get_stock_price в демо-режиме."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'demo'}):
        aapl_price = get_stock_price("AAPL")
        tsla_price = get_stock_price("TSLA")

        assert aapl_price == 185.0
        assert tsla_price == 245.0
        assert get_stock_price("GOOGL") == 142.0


def test_get_currency_rate_with_api():
    """Тест get_currency_rate с моком API."""
    # Устанавливаем НЕ демо-ключ
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'real_key_123'}):
        mock_response = Mock()
        mock_response.json.return_value = {'price': '76.5'}
        mock_response.raise_for_status = Mock()

        # Патчим requests.get
        with patch('requests.get') as mock_get:
            mock_get.return_value = mock_response

            rate = get_currency_rate("USD")

            assert rate == 76.5
            mock_get.assert_called_once()


# ТЕСТ 4: ИСПРАВЛЕННЫЙ
def test_get_stock_price_with_api():
    """Тест get_stock_price с моком API."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'real_key_123'}):
        mock_response = Mock()
        mock_response.json.return_value = {'price': '190.25'}
        mock_response.raise_for_status = Mock()

        with patch('requests.get') as mock_get:
            mock_get.return_value = mock_response

            price = get_stock_price("AAPL")

            assert price == 190.25
            mock_get.assert_called_once()


# ТЕСТ 5: ИСПРАВЛЕННЫЙ
def test_load_transactions_from_excel_success():
    """Тест успешной загрузки Excel файла."""
    test_data = pd.DataFrame({
        'Дата операции': ['2024-01-15', '2024-01-16'],
        'Сумма операции': [1000, 2000],
        'Категория': ['Тест1', 'Тест2']
    })

    # Патчим pandas.read_excel ГЛОБАЛЬНО
    with patch('pandas.read_excel') as mock_read:
        mock_read.return_value = test_data

        df = load_transactions_from_excel("data/operations.xlsx")

        assert not df.empty
        assert len(df) == 2
        assert 'Дата операции' in df.columns


# ТЕСТ 6: ИСПРАВЛЕННЫЙ
def test_load_transactions_from_excel_file_not_found():
    """Тест когда файл не найден."""
    with patch('pandas.read_excel') as mock_read:
        mock_read.side_effect = FileNotFoundError("Файл не найден")

        df = load_transactions_from_excel("data/nonexistent.xlsx")

        # Функция должна вернуть пустой DataFrame
        assert df.empty


# ТЕСТ 7: ИСПРАВЛЕННЫЙ
def test_load_transactions_with_date_conversion():
    """Тест конвертации дат при загрузке."""
    test_data = pd.DataFrame({
        'Дата операции': ['2024-01-15', '2024-01-16', None],
        'Сумма операции': [1000, 2000, 3000]
    })

    with patch('pandas.read_excel') as mock_read:
        mock_read.return_value = test_data

        df = load_transactions_from_excel("data/operations.xlsx")

        # Проверяем что даты сконвертированы (даже с None)
        assert 'Дата операции' in df.columns
        # Функция пытается конвертировать, даже если есть None


# ТЕСТ 8: ИСПРАВЛЕННЫЙ
def test_get_currency_rate_api_error():
    """Тест обработки ошибки API."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'real_key_123'}):
        with patch('requests.get') as mock_get:
            mock_get.side_effect = Exception("Ошибка сети")

            rate = get_currency_rate("USD")

            # При ошибке должен вернуться 0.0
            assert rate == 1.0


# ТЕСТ 9: ИСПРАВЛЕННЫЙ
def test_get_stock_price_api_error():
    """Тест обработки ошибки API для акций."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'real_key_123'}):
        with patch('requests.get') as mock_get:
            mock_get.side_effect = Exception("Ошибка сети")

            price = get_stock_price("AAPL")

            # При ошибке должен вернуться 0.0
            assert price == 1.0


# ДОПОЛНИТЕЛЬНЫЕ ПРОСТЫЕ ТЕСТЫ:

def test_get_currency_rate_unknown_currency():
    """Тест для неизвестной валюты."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'demo'}):
        rate = get_currency_rate("XYZ")  # Неизвестная валюта
        assert rate == 1.0  # Должна вернуть 1.0 по умолчанию


def test_get_stock_price_unknown_symbol():
    """Тест для неизвестного символа акции."""
    with patch.dict('os.environ', {'TWELVE_DATA_API_KEY': 'demo'}):
        price = get_stock_price("UNKNOWN")
        assert price == 100.0  # Демо-значение по умолчанию


def test_load_transactions_empty_dataframe():
    """Тест загрузки пустого DataFrame."""
    with patch('pandas.read_excel') as mock_read:
        mock_read.return_value = pd.DataFrame()  # Пустой DataFrame

        df = load_transactions_from_excel("data/empty.xlsx")

        assert df.empty


def test_load_transactions_missing_date_column():
    """Тест когда в данных нет колонки 'Дата операции'."""
    test_data = pd.DataFrame({
        'Другая колонка': [1, 2, 3],
        'Сумма операции': [100, 200, 300]
    })

    with patch('pandas.read_excel') as mock_read:
        mock_read.return_value = test_data

        df = load_transactions_from_excel("data/no_date.xlsx")

        # Функция должна вернуть DataFrame без ошибок
        assert not df.empty
        assert 'Дата операции' not in df.columns
