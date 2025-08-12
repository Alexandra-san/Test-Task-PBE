# Обработчик лог-файлов

Python скрипт для обработки JSON лог-файлов и генерации отчетов по эндпоинтам.

## Возможности

- Обработка нескольких лог-файлов одновременно
- Генерация отчетов среднего времени ответа по эндпоинтам
- Фильтрация логов по конкретной дате
- Расширяемая архитектура для добавления новых типов отчетов
- Комплексная обработка ошибок и валидация
- 88% покрытие тестами
- Код проверен линтером Ruff

## Примеры исполнения 

```bash
python main.py --file task/example1.log --report average
```

![alt text](https://github.com/Alexandra-san/Test-Task-PBE/blob/main/screenshots/example1.png?raw=true "Пример 1")


```bash
python main.py --file task/example2.log --report average
```

![alt text](https://github.com/Alexandra-san/Test-Task-PBE/blob/main/screenshots/example2.png?raw=true "Пример 2")


```bash
python main.py --file task/example1.log task/example2.log --report average
```

![alt text](https://github.com/Alexandra-san/Test-Task-PBE/blob/main/screenshots/example3.png?raw=true "Пример 3")


```bash
python main.py --file task/example1.log --report average --date 2025-06-22
```

![alt text](https://github.com/Alexandra-san/Test-Task-PBE/blob/main/screenshots/example4.png?raw=true "Пример 4")



## Установка

### С помощью uv (рекомендуется):

```bash
uv sync
```

### С помощью pip (альтернатива):

```bash
pip install -r requirements.txt
```

## Использование

### С uv:
Базовое использование:
```bash
uv run python main.py --file task/example1.log --report average
```

Несколько файлов:
```bash
uv run python main.py --file task/example1.log task/example2.log --report average
```

С фильтрацией по дате:
```bash
uv run python main.py --file task/example1.log --report average --date 2025-06-22
```

### С обычным Python:
Базовое использование:
```bash
python main.py --file task/example1.log --report average
```

Несколько файлов:
```bash
python main.py --file task/example1.log task/example2.log --report average
```

С фильтрацией по дате:
```bash
python main.py --file task/example1.log --report average --date 2025-06-22
```


### Получение справки:
```bash
uv run python main.py --help
```

### Фильтрация по дате:
```bash
uv run python main.py --file task/example1.log --report average --date 2025-06-22
```

## Тестирование

### С uv:
```bash
uv run pytest test_main.py -v --cov=main --cov-report=term-missing
```

### С обычным Python:
```bash
pytest test_main.py -v --cov=main --cov-report=term-missing
```

## Линтинг

Проверка кода с помощью Ruff:

### С uv:
```bash
uv run ruff check .
```

### С обычным Python:
```bash
ruff check .
```