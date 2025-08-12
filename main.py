#!/usr/bin/env python3
"""
Скрипт для обработки лог-файлов и генерации отчетов из JSON логов.
Использование: python main.py --file file1.log file2.log --report average [--date 2025-06-22]
"""

import argparse
import json
import sys
from datetime import datetime
from typing import List, Dict, Any
from collections import defaultdict
from pathlib import Path

from tabulate import tabulate

class LogProcessor:
    """Обрабатывает лог-файлы и генерирует отчеты."""
    
    def __init__(self):
        self.logs = []
    
    def load_files(self, file_paths: List[str]) -> None:
        """Загружает и парсит JSON лог-файлы."""
        for file_path in file_paths:
            try:
                with open(file_path, 'r', encoding='utf-8') as file:
                    for line_num, line in enumerate(file, 1):
                        line = line.strip()
                        if not line:
                            continue
                        
                        try:
                            log_entry = json.loads(line)
                            self._validate_log_entry(log_entry, file_path, line_num)
                            self.logs.append(log_entry)
                        except json.JSONDecodeError as e:
                            print(f"Предупреждение: Некорректный JSON в {file_path}:{line_num} - {e}")
                        except ValueError as e:
                            print(f"Предупреждение: Некорректная запись в {file_path}:{line_num} - {e}")
                            
            except FileNotFoundError:
                print(f"Ошибка: Файл не найден: {file_path}")
                sys.exit(1)
            except PermissionError:
                print(f"Ошибка: Доступ запрещен: {file_path}")
                sys.exit(1)
    
    def _validate_log_entry(self, entry: Dict[str, Any], file_path: str, line_num: int) -> None:
        """Проверяет обязательные поля в записи лога."""
        required_fields = ['@timestamp', 'url', 'response_time']
        for field in required_fields:
            if field not in entry:
                raise ValueError(f"Отсутствует обязательное поле: {field}")
        
        # Проверяем, что response_time является числом
        try:
            float(entry['response_time'])
        except (ValueError, TypeError):
            raise ValueError(f"Некорректное значение response_time: {entry.get('response_time')}")
    
    def filter_by_date(self, date_str: str) -> None:
        """Фильтрует логи по указанной дате."""
        try:
            target_date = datetime.fromisoformat(date_str.replace('Z', '+00:00')).date()
        except ValueError:
            print(f"Ошибка: Некорректный формат даты: {date_str}. Используйте формат YYYY-MM-DD.")
            sys.exit(1)
        
        filtered_logs = []
        for log in self.logs:
            try:
                log_date = datetime.fromisoformat(log['@timestamp'].replace('Z', '+00:00')).date()
                if log_date == target_date:
                    filtered_logs.append(log)
            except ValueError:
                continue
        
        self.logs = filtered_logs


class ReportGenerator:
    """Генерирует различные типы отчетов из данных логов."""
    
    @staticmethod
    def generate_average_report(logs: List[Dict[str, Any]]) -> List[List[Any]]:
        """Генерирует отчет среднего времени ответа по эндпоинтам."""
        if not logs:
            return []
        
        endpoint_data = defaultdict(lambda: {'total_time': 0.0, 'count': 0})
        
        for log in logs:
            url = log['url']
            response_time = float(log['response_time'])
            
            endpoint_data[url]['total_time'] += response_time
            endpoint_data[url]['count'] += 1
        
        # Сортируем по количеству запросов (убывание), затем по имени эндпоинта
        sorted_endpoints = sorted(
            endpoint_data.items(),
            key=lambda x: (-x[1]['count'], x[0])
        )
        
        report_data = []
        for i, (endpoint, data) in enumerate(sorted_endpoints):
            avg_response_time = data['total_time'] / data['count']
            report_data.append([
                i,
                endpoint,
                data['count'],
                f"{avg_response_time:.3f}"
            ])
        
        return report_data


def create_argument_parser() -> argparse.ArgumentParser:
    """Создает и настраивает парсер аргументов командной строки."""
    parser = argparse.ArgumentParser(
        description='Обработка лог-файлов и генерация отчетов',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Примеры использования:
  python main.py --file example1.log --report average
  python main.py --file example1.log example2.log --report average
  python main.py --file example1.log --report average --date 2025-06-22
        '''
    )
    
    parser.add_argument(
        '--file',
        nargs='+',
        required=True,
        help='Лог-файл(ы) для обработки'
    )
    
    parser.add_argument(
        '--report',
        choices=['average'],
        required=True,
        help='Тип генерируемого отчета'
    )
    
    parser.add_argument(
        '--date',
        help='Фильтровать логи по дате (формат YYYY-MM-DD)'
    )
    
    return parser


def main():
    """Главная точка входа в программу."""
    parser = create_argument_parser()
    args = parser.parse_args()
    
    # Проверяем существование файлов
    for file_path in args.file:
        if not Path(file_path).exists():
            print(f"Ошибка: Файл не существует: {file_path}")
            sys.exit(1)
    
    # Обрабатываем логи
    processor = LogProcessor()
    processor.load_files(args.file)
    
    if not processor.logs:
        print("Не найдено корректных записей в логах.")
        return
    
    # Применяем фильтр по дате, если указан
    if args.date:
        processor.filter_by_date(args.date)
        if not processor.logs:
            print(f"Не найдено записей для даты: {args.date}")
            return
    
    # Генерируем отчет
    if args.report == 'average':
        report_data = ReportGenerator.generate_average_report(processor.logs)
        
        if not report_data:
            print("Нет данных для генерации отчета.")
            return
        
        headers = ['--', 'handler', 'total', 'avg_response_time']
        table = tabulate(report_data, headers=headers, tablefmt='plain')
        print(table)
    
    else:
        print(f"Ошибка: Неподдерживаемый тип отчета: {args.report}")
        sys.exit(1)


if __name__ == '__main__':
    main()
