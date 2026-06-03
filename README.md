# Приложение «Обувь» (Python + SQLite + .exe)

## Запуск из исходников
1) Установить зависимости:
```bash
pip install -r requirements.txt
```

2) Запустить:
```bash
python -m src.app
```

## Создание .exe
```bash
pyinstaller --noconfirm --onefile --windowed -n Обувь src/app.py
```

## Данные
При первом запуске приложение создаст SQLite базу (`data/app.db`) и импортирует данные из папки `import/`:
- `Tovar.xlsx`
- `user_import.xlsx`
- `Заказ_import.xlsx`
- `Пункты выдачи_import.xlsx`

Если названия колонок в Excel отличаются от ожидаемых — приложение выведет ошибку с подсказкой в консоль.

