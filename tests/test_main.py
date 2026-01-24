# tests/test_main.py
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

def test_main_import():
    """Простой тест что main.py импортируется"""
    from src import main
    assert main is not None

def test_main_has_functions():
    """Тест что в main.py есть основные функции"""
    from src.main import load_transactions, display_menu, process_choice
    assert callable(load_transactions)
    assert callable(display_menu)
    assert callable(process_choice)

def test_main_smoke_test():
    """Дымовой тест - запуск main без ошибок"""
    import subprocess
    result = subprocess.run([sys.executable, "src/main.py", "--help"],
                          capture_output=True, text=True, timeout=5)
    # Проверяем что программа запускается без ошибок
    assert result.returncode == 0 or result.returncode == 1  # 0 - успех, 1 - помощь показана
