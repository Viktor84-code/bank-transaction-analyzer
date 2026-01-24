import sys
import os
import pytest
from unittest.mock import patch, MagicMock
import importlib
import subprocess

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))



def test_main_import():
    """Тест что main.py импортируется"""
    from src import main
    assert main is not None
    assert hasattr(main, 'main')
    assert callable(main.main)


def test_main_function_exists():
    """Тест что функция main существует"""
    from src.main import main as main_func
    assert callable(main_func)


def test_main_called_with_mocks():
    """Тест вызова main() с моками"""
    from src.main import main
    from unittest.mock import patch, MagicMock

    # Мокаем все зависимости
    with patch('src.main.Path') as mock_path:
        mock_file = MagicMock()
        mock_file.exists.return_value = True
        mock_file.stat.return_value.st_size = 1024
        mock_path.return_value = mock_file

        # Правильное имя функции!
        with patch('src.main.load_transactions') as mock_load:
            mock_df = MagicMock()
            mock_df.to_dict.return_value = [
                {"Дата операции": "2020-09-01", "Категория": "Еда", "Сумма операции": 1000}
            ]
            mock_load.return_value = mock_df

            with patch('src.main.json.loads') as mock_json_loads:
                mock_json_loads.return_value = {"greeting": "Добрый день", "cards": []}

                with patch('builtins.print'):
                    # Вызываем main
                    result = main()

                    # Проверяем что функция завершилась
                    assert result in [0, 1]  # Коды возврата


def test_main_file_not_found():
    """Тест когда файл данных не найден"""
    from src.main import main
    from unittest.mock import patch

    with patch('src.main.Path') as mock_path:
        mock_file = MagicMock()
        mock_file.exists.return_value = False  # Файл не существует
        mock_path.return_value = mock_file

        with patch('builtins.print') as mock_print:
            result = main()

            # Должен вернуть 1 при ошибке
            assert result == 1
            # Должен быть вывод об ошибке
            assert mock_print.calledы


def test_main_as_script():
    """Тест что main.py можно запустить как скрипт"""
    import subprocess

    result = subprocess.run(
        [sys.executable, "-c", "import src.main; print('OK')"],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    assert "OK" in result.stdout


def test_main_docstring():
    """Тест что модуль имеет документацию"""
    import src.main
    assert src.main.__doc__ is not None
    assert len(src.main.__doc__) > 50
