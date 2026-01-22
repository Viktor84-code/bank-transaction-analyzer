#!/usr/bin/env python3
"""
Основной модуль приложения для анализа банковских транзакций.
Запуск: python main.py
"""

import sys
from pathlib import Path


def main() -> None:
    """Основная функция приложения."""
    print("=" * 50)
    print("БАНКОВСКИЙ АНАЛИЗАТОР ТРАНЗАКЦИЙ")
    print("=" * 50)
    print()

    # Проверка наличия данных
    data_file = Path("data/operations.xlsx")
    if data_file.exists():
        print(f"✅ Данные найдены: {data_file}")
        print(f"   Размер: {data_file.stat().st_size / 1024:.1f} KB")
    else:
        print(f"⚠️  Файл данных не найден: {data_file}")
        print("   Поместите operations.xlsx в папку data/")

    print()
    print("Доступные функциональности (будут реализованы):")
    print("1. 📊 Веб-страницы: Главная, События")
    print("2. 🔍 Сервисы: Поиск, Анализ кешбэка, Инвесткопилка")
    print("3. 📈 Отчёты: Траты по категориям, по дням недели")
    print()
    print("Для запуска конкретной функции используйте:")
    print("  python -m src.views   # Веб-страницы")
    print("  python -m src.services  # Сервисы")
    print("  python -m src.reports   # Отчёты")

    return 0


if __name__ == "__main__":
    sys.exit(main())
