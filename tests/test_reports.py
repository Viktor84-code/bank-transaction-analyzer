# tests/test_reports.py
import json
import os
from datetime import datetime

import pandas as pd
import pytest

from src.reports import save_report_to_file, spending_by_category, spending_by_weekday, spending_by_workday


@pytest.fixture
def sample_transactions():
    """Фикстура с тестовыми данными транзакций."""
    data = {
        "Дата операции": [
            "2024-01-15 12:00:00",  # Добавил время
            "2024-01-20 14:30:00",
            "2024-02-10 09:15:00",
            "2024-03-05 18:45:00",
            "2024-04-01 11:00:00",
            "2023-12-01 10:00:00",  # Эта транзакция вне периода
        ],
        "Категория": ["Супермаркеты", "Супермаркеты", "Рестораны", "Супермаркеты", "Транспорт", "Супермаркеты"],
        "Сумма операции": [1000.0, 2000.0, 1500.0, 3000.0, 500.0, 800.0],
        "Описание": ["Покупка 1", "Покупка 2", "Ужин", "Покупка 3", "Такси", "Старая покупка"],
    }
    return pd.DataFrame(data)


@pytest.fixture
def rich_transactions():
    """Фикстура с БОГАТЫМИ тестовыми данными (для отчётов по дням)."""
    data = {
        "Дата операции": [
            # РАБОЧИЕ ДНИ (пн-пт) - 9 транзакций
            "2024-01-15 11:47:00",  # понедельник
            "2024-01-16 17:45:00",  # вторник
            "2024-01-17 14:124:00",  # среда
            "2024-01-18 08:20:00",  # четверг
            "2024-01-19 10:10:00",  # пятница
            "2024-01-22 16:50:00",  # понедельник
            "2024-01-24 13:14:00",  # среда
            "2024-02-13 18:20:00",  # вторник
            "2024-03-05 20:10:00",  # вторник
            # ВЫХОДНЫЕ ДНИ (сб-вс) - 4 транзакции
            "2024-01-20 12:20:00",  # суббота
            "2024-01-21 10:30:00",  # воскресенье
            "2024-01-27 11:11:00",  # суббота
            "2024-01-28 17:25:00",  # воскресенье
        ],
        "Категория": [
            "Супермаркеты",
            "Супермаркеты",
            "Рестораны",
            "Супермаркеты",
            "Транспорт",
            "Развлечения",
            "Кафе",
            "Супермаркеты",
            "Супермаркеты",
            "Рестораны",
            "Кино",
            "Кафе",
            "Такси",
        ],
        "Сумма операции": [
            # Рабочие дни
            1000.0,
            2000.0,
            1500.0,
            3000.0,
            500.0,
            1200.0,
            800.0,
            2500.0,
            1800.0,
            # Выходные дни
            2000.0,
            700.0,
            900.0,
            600.0,
        ],
        "Описание": [
            "Покупка 1",
            "Покупка 2",
            "Ужин",
            "Покупка 3",
            "Такси",
            "Кинотеатр",
            "Кофе",
            "Покупка 4",
            "Покупка 5",
            "Ресторан СБ",
            "Кино ВС",
            "Кафе СБ",
            "Такси ВС",
        ],
    }
    return pd.DataFrame(data)


def test_spending_by_category_basic(sample_transactions):
    """Базовый тест отчёта по категории."""
    result = spending_by_category(sample_transactions, "Супермаркеты", "2024-03-31")

    # Проверяем структуру ответа
    assert "report_name" in result
    assert result["report_name"] == "spending_by_category"
    assert result["category"] == "Супермаркеты"

    # Проверяем период (3 месяца назад от 2024-03-31)
    assert result["period_start"] == "2024-01-01"  # 31.03 - 90 дней = 01.01
    assert result["period_end"] == "2024-03-31"

    # Проверяем расчёты
    # В период попадают: 1000 (15.01) + 2000 (20.01) + 3000 (05.03) = 6000
    assert result["total_spent"] == 6000.0
    assert result["transaction_count"] == 3
    assert result["average_transaction"] == 2000.0  # 6000 / 3


def test_spending_by_category_no_data(sample_transactions):
    """Тест с категорией, по которой нет данных."""
    result = spending_by_category(sample_transactions, "Несуществующая категория", "2024-03-31")

    assert result["category"] == "Несуществующая категория"
    assert result["total_spent"] == 0.0
    assert result["transaction_count"] == 0
    assert result["average_transaction"] == 0.0


def test_spending_by_category_current_date(sample_transactions):
    """Тест с текущей датой (date=None)."""
    # Мокаем текущую дату для теста
    from unittest.mock import patch

    with patch("src.reports.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 3, 31)
        mock_datetime.strptime = datetime.strptime

        result = spending_by_category(sample_transactions, "Супермаркеты")

        assert result["period_end"] == "2024-03-31"
        # Период должен быть 3 месяца назад от текущей даты
        assert result["period_start"] == "2024-01-01"


def test_spending_by_category_invalid_date(sample_transactions):
    """Тест с невалидной датой."""
    result = spending_by_category(sample_transactions, "Супермаркеты", "невалидная-дата")

    assert "error" in result
    assert result["category"] == "Супермаркеты"


def test_save_report_to_file_decorator(sample_transactions, tmp_path):
    """Тест декоратора сохранения в файл."""
    import os
    import tempfile

    # Создаём временный файл
    with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as tmp_file:
        test_filename = tmp_file.name

    try:
        # Создаём декорированную функцию с конкретным именем файла
        @save_report_to_file(filename=test_filename)
        def test_function(data):
            return {"test": "data", "value": 42}

        # Вызываем функцию
        result = test_function(sample_transactions)
        assert result

        # Проверяем что файл создался
        assert os.path.exists(test_filename)

        # Проверяем содержимое файла
        with open(test_filename, "r", encoding="utf-8") as f:
            file_content = json.load(f)

        assert file_content == {"test": "data", "value": 42}

    finally:
        # Удаляем временный файл
        if os.path.exists(test_filename):
            os.remove(test_filename)


def test_save_report_to_file_auto_name():
    """Тест декоратора с автоматическим именем файла."""
    # Используем мок для datetime чтобы имя файла было предсказуемым
    from unittest.mock import patch

    with patch("src.reports.datetime") as mock_datetime:
        mock_datetime.now.return_value = datetime(2024, 1, 1, 12, 0, 0)

        @save_report_to_file()
        def test_function():
            return {"auto": "filename"}

        result = test_function()
        assert result

        # Проверяем что файл создался с ожидаемым именем
        expected_filename = "report_test_function_20240101_120000.json"
        assert os.path.exists(expected_filename)

        # Убираем за собой
        if os.path.exists(expected_filename):
            os.remove(expected_filename)


def test_spending_by_weekday_basic(sample_transactions):
    """Базовый тест отчёта по дням недели."""
    # Добавляем больше данных для теста
    extra_data = {
        "Дата операции": ["2024-01-22", "2024-02-14", "2024-03-20"],  # 2 среды, 1 понедельник
        "Категория": ["Тест1", "Тест2", "Тест3"],
        "Сумма операции": [100.0, 200.0, 300.0],  # Итого 500 (200+300 для сред)
        "Описание": ["Тест", "Тест", "Тест"],
    }
    extra_df = pd.DataFrame(extra_data)
    test_data = pd.concat([sample_transactions, extra_df], ignore_index=True)

    result = spending_by_weekday(test_data, "2024-03-31")

    assert result["report_name"] == "spending_by_weekday"
    assert result["period_start"] == "2024-01-01"
    assert result["period_end"] == "2024-03-31"

    # Проверяем что есть статистика по дням
    assert "weekday_stats" in result
    assert len(result["weekday_stats"]) == 7  # Все дни недели

    # Проверяем среду (среда = 2)
    # В среду у нас 2 транзакции: 200 + 300 = 500, среднее 250
    if "Среда" in result["weekday_stats"]:
        wed_stats = result["weekday_stats"]["Среда"]
        assert wed_stats["total_spent"] == 500.0
        assert wed_stats["transaction_count"] == 2
        assert wed_stats["average_spent"] == 250.0


def test_spending_by_weekday_no_data():
    """Тест отчёта по дням недели без данных."""
    empty_data = {"Дата операции": [], "Категория": [], "Сумма операции": [], "Описание": []}
    empty_df = pd.DataFrame(empty_data)

    result = spending_by_weekday(empty_df, "2024-03-31")

    assert result["report_name"] == "spending_by_weekday"
    assert "message" in result
    assert result["weekday_stats"] == {}


def test_spending_by_workday_basic(sample_transactions):
    """Базовый тест отчёта по рабочим/выходным дням."""
    result = spending_by_workday(sample_transactions, "2024-03-31")

    assert result["report_name"] == "spending_by_workday"
    assert result["period_start"] == "2024-01-01"
    assert result["period_end"] == "2024-03-31"

    # Проверяем структуру
    assert "workday_stats" in result
    assert "Рабочий день" in result["workday_stats"]
    assert "Выходной день" in result["workday_stats"]
    assert "insights" in result

    # Проверяем что есть данные
    assert result["total_transactions"] > 0


def test_spending_by_workday_only_workdays():
    """Тест когда есть только рабочие дни."""
    workday_data = {
        "Дата операции": ["2024-01-15", "2024-01-16", "2024-01-17"],  # Пн, Вт, Ср
        "Категория": ["Тест", "Тест", "Тест"],
        "Сумма операции": [100.0, 200.0, 300.0],
        "Описание": ["Тест", "Тест", "Тест"],
    }
    workday_df = pd.DataFrame(workday_data)

    result = spending_by_workday(workday_df, "2024-01-31")

    assert result["workday_stats"]["Рабочий день"]["transaction_count"] == 3
    assert result["workday_stats"]["Выходной день"]["transaction_count"] == 0
    assert result["workday_stats"]["Выходной день"]["total_spent"] == 0.0


def test_spending_by_workday_only_weekends():
    """Тест когда есть только выходные дни."""
    weekend_data = {
        "Дата операции": ["2024-01-20", "2024-01-21", "2024-01-27"],  # Сб, Вс, Сб
        "Категория": ["Тест", "Тест", "Тест"],
        "Сумма операции": [100.0, 200.0, 300.0],
        "Описание": ["Тест", "Тест", "Тест"],
    }
    weekend_df = pd.DataFrame(weekend_data)

    result = spending_by_workday(weekend_df, "2024-01-31")

    assert result["workday_stats"]["Выходной день"]["transaction_count"] == 3
    assert result["workday_stats"]["Рабочий день"]["transaction_count"] == 0
    assert result["workday_stats"]["Рабочий день"]["total_spent"] == 0.0


def test_spending_by_workday_invalid_date(sample_transactions):
    """Тест с невалидной датой."""
    result = spending_by_workday(sample_transactions, "невалидная-дата")

    assert "error" in result
    assert result["report_name"] == "spending_by_workday"


def test_all_reports_integration(sample_transactions):
    """Интеграционный тест всех отчётов."""
    # Тест 1: Траты по категории
    cat_result = spending_by_category(sample_transactions, "Супермаркеты", "2024-03-31")
    assert cat_result["report_name"] == "spending_by_category"

    # Тест 2: Траты по дням недели
    weekday_result = spending_by_weekday(sample_transactions, "2024-03-31")
    assert weekday_result["report_name"] == "spending_by_weekday"

    # Тест 3: Траты в рабочий/выходной день
    workday_result = spending_by_workday(sample_transactions, "2024-03-31")
    assert workday_result["report_name"] == "spending_by_workday"

    # Проверяем что все отчёты создали файлы (через декоратор)
    # Файлы создаются с текущим временем, так что просто проверяем что нет ошибок
    assert "error" not in cat_result
    assert "error" not in weekday_result
    assert "error" not in workday_result


def test_parse_date_string():
    """Тестируем парсинг строк с датами"""
    from src.reports import parse_date_string

    # Тест 1: Полный формат с временем
    result1 = parse_date_string("2024-01-15 10:30:00")
    assert result1.year == 2024
    assert result1.month == 1
    assert result1.day == 15
    assert result1.hour == 10
    assert result1.minute == 30

    # Тест 2: Только дата
    result2 = parse_date_string("2024-01-15")
    assert result2.year == 2024
    assert result2.month == 1
    assert result2.day == 15
    assert result2.hour == 0  # Время по умолчанию 00:00:00

    # Тест 3: Неверный формат (должно вызывать ValueError)
    import pytest

    with pytest.raises(ValueError, match="Неверный формат даты"):
        parse_date_string("15-01-2024")  # Неправильный формат


def test_convert_date_column():
    """Тестируем функцию конвертации столбца с датами"""
    import pandas as pd

    from src.reports import convert_date_column

    # Тест 1: Нормальные даты
    df1 = pd.DataFrame({"Дата операции": ["2024-01-15", "2024-01-16", "2024-01-17"]})
    result1 = convert_date_column(df1)
    assert pd.api.types.is_datetime64_any_dtype(result1["Дата операции"])

    # Тест 2: Даты с разными форматами
    df2 = pd.DataFrame({"Дата операции": ["2024-01-15", "2024-01-16 10:30:00", "2024-01-17"]})
    result2 = convert_date_column(df2)
    assert pd.api.types.is_datetime64_any_dtype(result2["Дата операции"])

    # Тест 3: Столбец отсутствует
    df3 = pd.DataFrame({"Другой столбец": [1, 2, 3]})
    result3 = convert_date_column(df3, "Несуществующий столбец")
    pd.testing.assert_frame_equal(df3, result3)

    # Тест 4: Некорректные даты (должны стать NaT)
    df4 = pd.DataFrame({"Дата операции": ["не дата", "2024-01-15", "2024-13-45"]})
    result4 = convert_date_column(df4)
    assert pd.api.types.is_datetime64_any_dtype(result4["Дата операции"])
    assert result4["Дата операции"].isna().sum() == 2

    # Тест 5: Кастомное имя столбца
    df5 = pd.DataFrame({"custom_date": ["2024-01-15", "2024-01-16"]})
    result5 = convert_date_column(df5, "custom_date")
    assert pd.api.types.is_datetime64_any_dtype(result5["custom_date"])
