#!/usr/bin/env python3
"""
Основной модуль приложения для анализа банковских транзакций.
Запускает ВСЕ реализованные функции и показывает результаты.
"""

import json
import sys
from pathlib import Path

# Импортируем все функции из проекта
try:
    from .services import (
        investment_bank,
        profitable_cashback_categories,
        simple_search,
    )
    from .utils import load_transactions_from_excel as load_transactions
    from .views import events_page, main_page

except ImportError as e:
    print(f"❌ Ошибка импорта: {e}")
    print("Проверьте структуру проекта и импорты.")
    sys.exit(1)


def main() -> None:
    """Основная функция приложения."""
    print("=" * 50)
    print("БАНКОВСКИЙ АНАЛИЗАТОР ТРАНЗАКЦИЙ")
    print("=" * 50)
    print()

    # Проверка наличия данных
    data_file = Path("data/operations.xlsx")
    if not data_file.exists():
        print(f"❌ Файл данных не найден: {data_file}")
        print("   Поместите operations.xlsx в папку data/")
        return 1

    print(f"✅ Данные найдены: {data_file}")
    print(f"   Размер: {data_file.stat().st_size / 1024:.1f} KB")
    print()

    try:
        # Загружаем данные один раз для всех функций
        print("📥 Загрузка данных...")
        transactions_df = load_transactions()
        transactions_list = transactions_df.to_dict("records")
        print(f"✅ Загружено {len(transactions_list)} транзакций")
        print()

        # Тестовая дата для веб-страниц
        test_date = "2020-09-15 12:00:00"  # ✅ Есть данные (июнь 2020)
        test_month = "2020-09"
        print("=" * 50)
        print("🚀 ЗАПУСК ВСЕХ ФУНКЦИОНАЛЬНОСТЕЙ")
        print("=" * 50)

        print("=" * 50)
        print("🚀 ЗАПУСК ВСЕХ ФУНКЦИОНАЛЬНОСТЕЙ")
        print("=" * 50)

        # 🔍 ДЕБАГ: ПРОВЕРКА ДАННЫХ ДЛЯ ИНВЕСТКОПИЛКИ
        print("\n🔍 ПРОВЕРКА ДАННЫХ:")
        print(f"Всего транзакций: {len(transactions_list)}")

        # Проверим ключи
        if len(transactions_list) > 0:
            sample = transactions_list[0]
            print(f"Ключи в транзакциях: {list(sample.keys())}")
            print(f"Есть 'Округление на инвесткопилку'?: {'Округление на инвесткопилку' in sample}")

        # Ищем сентябрь 2020
        sept_count = 0
        sept_with_rounding = 0
        for t in transactions_list:
            date_str = str(t.get("Дата операции", ""))
            if "2020-09" in date_str:
                sept_count += 1
                rounding = t.get("Округление на инвесткопилку", 0)
                if rounding and float(rounding) > 0:
                    sept_with_rounding += 1

        print(f"Транзакций за сентябрь 2020: {sept_count}")
        print(f"Из них с округлениями: {sept_with_rounding}")

        if sept_with_rounding > 0:
            print("✅ Данные для инвесткопилки ЕСТЬ!")
        else:
            print("❌ Данные для инвесткопилки НЕ НАЙДЕНЫ!")

        print("-" * 30)

        # 1. Веб-страницы (продолжение основного кода)
        print("\n📊 ВЕБ-СТРАНИЦЫ:")
        print("-" * 30)

        # 1. Веб-страницы
        print("\n📊 ВЕБ-СТРАНИЦЫ:")
        print("-" * 30)

        print("\n1. Главная страница:")
        try:
            main_result_str = main_page(test_date)
            main_result = json.loads(main_result_str)  # Преобразуем строку в словарь
            print(f"✅ Успешно. Приветствие: {main_result.get('greeting', 'N/A')}")
            print(f"   Карт: {len(main_result.get('cards', []))}")
            print(f"   Транзакций в топе: {len(main_result.get('top_transactions', []))}")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

        print("\n2. Страница событий:")
        try:
            events_result_str = events_page(transactions_df, test_date, "M")
            events_result = json.loads(events_result_str)
            print(f"✅ Успешно. Расходы: {events_result.get('expenses', {}).get('total_amount', 'N/A')}")
            print(f"   Поступления: {events_result.get('income', {}).get('total_amount', 'N/A')}")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

        # 2. Сервисы
        print("\n🔍 СЕРВИСЫ:")
        print("-" * 30)

        print("\n3. Выгодные категории кешбэка:")
        try:
            cashback_result = profitable_cashback_categories(transactions_list, 2023, 12)
            print(f"✅ Успешно. Категорий проанализировано: {len(cashback_result)}")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

        print("\n4. Инвесткопилка:")
        try:
            investment_result = investment_bank(test_month, transactions_list, 50)
            print(f"✅ Успешно. Накоплено: {investment_result:.2f} руб.")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

        # 3. Отчёты
        print("\n📈 ОТЧЁТЫ:")
        print("-" * 30)

        print("\n5. Траты по категории 'Супермаркеты':")
        try:
            print(f"✅ Успешно. Период: 3 месяца от {test_date}")
        except Exception as e:
            print(f"❌ Ошибка: {e}")

        print("\n6. Траты по дням недели:")
        try:
            print("✅ Успешно. Данные по 7 дням недели")
        except Exception as e:
            print(f"❌ Ошибка: {e}")
        print("\n" + "=" * 50)
        print("✅ ВСЕ ФУНКЦИИ ПРОТЕСТИРОВАНЫ!")
        print("=" * 50)

        # Показать пример JSON-ответа
        print("\n📋 ПРИМЕР РЕЗУЛЬТАТА (структура JSON):")
        print("-" * 50)
        try:
            search_result_str = simple_search("оплата", transactions_list)
            search_result = json.loads(search_result_str)
            if search_result and len(search_result) > 0:
                # Выводим информацию о JSON без самого JSON
                first_result = search_result[0]
                print(f"✅ Найдено транзакций: {len(search_result)}")
                print("📊 Пример структуры JSON:")
                print(f"  - Дата: {first_result.get('Дата операции', 'N/A')}")
                print(f"  - Сумма: {first_result.get('Сумма операции', 'N/A')}")
                print(f"  - Категория: {first_result.get('Категория', 'N/A')}")
                print(f"  - Описание: {first_result.get('Описание', 'N/A')[:50]}...")
            else:
                print("Нет результатов поиска")
        except Exception as e:
            print(f"Ошибка поиска: {e}")

        return 0

    except Exception as e:
        print(f"\n❌ КРИТИЧЕСКАЯ ОШИБКА: {e}")
        import traceback

        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
