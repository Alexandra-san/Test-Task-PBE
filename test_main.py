#!/usr/bin/env python3
"""
Тесты для скрипта, обрабатывающего логи.
"""

import platform
import pytest
import json
import tempfile
import os
from unittest.mock import patch

from main import LogProcessor, ReportGenerator, create_argument_parser, main


RUNNING_ON_WINDOWS = platform.system() == "Windows"


class TestLogProcessor:
    """Тест-кейсы для класса LogProcessor."""

    def test_init(self):
        """Тест инициализации LogProcessor."""
        processor = LogProcessor()
        assert processor.logs == []

    def test_validate_log_entry_valid(self):
        """Тест валидации валидной записи log."""
        processor = LogProcessor()
        valid_entry = {
            "@timestamp": "2025-06-22T13:57:32+00:00",
            "url": "/api/test",
            "response_time": 0.5
        }
        
        # Никакие ошибки подниматься не должны
        processor._validate_log_entry(valid_entry, "test.log", 1)

    def test_validate_log_entry_missing_field(self):
        """Тест провала валидации при отсутствующих полях."""
        processor = LogProcessor()
        
        # Missing @timestamp
        invalid_entry = {
            "url": "/api/test",
            "response_time": 0.5
        }
        
        with pytest.raises(ValueError, match="Отсутствует обязательное поле: @timestamp"):
            processor._validate_log_entry(invalid_entry, "test.log", 1)

    def test_validate_log_entry_invalid_response_time(self):
        """Тест провала валидации при неверном response_time."""
        processor = LogProcessor()
        
        invalid_entry = {
            "@timestamp": "2025-06-22T13:57:32+00:00",
            "url": "/api/test",
            "response_time": "not_a_number"
        }
        
        with pytest.raises(ValueError, match="Некорректное значение response_time"):
            processor._validate_log_entry(invalid_entry, "test.log", 1)

    def test_load_files_valid_json(self):
        """Тест загрузки валидных JSON лог-файлов."""
        processor = LogProcessor()
        
        log_content = '''{"@timestamp": "2025-06-22T13:57:32+00:00", "url": "/api/test1", "response_time": 0.5}
{"@timestamp": "2025-06-22T13:57:33+00:00", "url": "/api/test2", "response_time": 0.3}'''
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write(log_content)
            f.flush()
            
            try:
                processor.load_files([f.name])
                
                assert len(processor.logs) == 2
                assert processor.logs[0]['url'] == '/api/test1'
                assert processor.logs[1]['url'] == '/api/test2'
                
            finally:
                if RUNNING_ON_WINDOWS:
                    f.close()
                os.unlink(f.name)

    def test_load_files_with_invalid_lines(self):
        """Тест загрузки лог-файлов с некоторыми некорректными JSON строками."""
        processor = LogProcessor()
        
        log_content = '''{"@timestamp": "2025-06-22T13:57:32+00:00", "url": "/api/test1", "response_time": 0.5}
invalid json line
{"@timestamp": "2025-06-22T13:57:33+00:00", "url": "/api/test2", "response_time": 0.3}
{"missing_url": "should_fail"}'''
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write(log_content)
            f.flush()
            
            try:
                with patch('builtins.print'):  # Suppress warning prints
                    processor.load_files([f.name])
                
                # Should only load the 2 valid entries
                assert len(processor.logs) == 2
                assert processor.logs[0]['url'] == '/api/test1'
                assert processor.logs[1]['url'] == '/api/test2'
                
            finally:
                if RUNNING_ON_WINDOWS:
                    f.close()
                os.unlink(f.name)

    def test_load_files_nonexistent_file(self):
        """Тест загрузки несуществующих файлов - поднимается ошибка SystemExit."""
        processor = LogProcessor()
        
        with pytest.raises(SystemExit):
            processor.load_files(['/nonexistent/file.log'])

    def test_filter_by_date(self):
        """Тест функциональности фильтрации даты."""
        processor = LogProcessor()
        processor.logs = [
            {"@timestamp": "2025-06-22T13:57:32+00:00", "url": "/api/test1", "response_time": 0.5},
            {"@timestamp": "2025-06-23T13:57:32+00:00", "url": "/api/test2", "response_time": 0.3},
            {"@timestamp": "2025-06-22T15:30:00+00:00", "url": "/api/test3", "response_time": 0.7}
        ]
        
        processor.filter_by_date("2025-06-22")
        
        assert len(processor.logs) == 2
        assert all("2025-06-22" in log["@timestamp"] for log in processor.logs)

    def test_filter_by_date_invalid_format(self):
        """Тест фильтрации по дате с некорректным форматом даты."""
        processor = LogProcessor()
        processor.logs = [
            {"@timestamp": "2025-06-22T13:57:32+00:00", "url": "/api/test1", "response_time": 0.5}
        ]
        
        with pytest.raises(SystemExit):
            processor.filter_by_date("invalid-date")


class TestReportGenerator:
    """Тест-кейсы для класса ReportGenerator."""

    def test_generate_average_report_empty(self):
        """Тест генерации отчёта с пустыми логами."""
        result = ReportGenerator.generate_average_report([])
        assert result == []

    def test_generate_average_report_single_endpoint(self):
        """Тест генерации отчёта с одним эндпойнтом."""
        logs = [
            {"url": "/api/test", "response_time": 0.5},
            {"url": "/api/test", "response_time": 0.3}
        ]
        
        result = ReportGenerator.generate_average_report(logs)
        
        assert len(result) == 1
        assert result[0] == [0, "/api/test", 2, "0.400"]

    def test_generate_average_report_multiple_endpoints(self):
        """Тест генерации отчёта с несколькими эндпойнтами."""
        logs = [
            {"url": "/api/test1", "response_time": 0.5},
            {"url": "/api/test1", "response_time": 0.3},
            {"url": "/api/test2", "response_time": 0.7},
            {"url": "/api/test1", "response_time": 0.2}
        ]
        
        result = ReportGenerator.generate_average_report(logs)
        
        assert len(result) == 2
        # Should be sorted by count descending (test1 has 3 requests, test2 has 1)
        assert result[0][1] == "/api/test1"
        assert result[0][2] == 3  # count
        assert result[0][3] == "0.333"  # average: (0.5 + 0.3 + 0.2) / 3
        
        assert result[1][1] == "/api/test2"
        assert result[1][2] == 1  # count
        assert result[1][3] == "0.700"  # average: 0.7


class TestArgumentParser:
    """Тест-кейсы для парсера аргументов."""

    def test_create_argument_parser(self):
        """Тест создания парсера аргументов и базового функционала."""
        parser = create_argument_parser()
        
        # Test valid arguments
        args = parser.parse_args(['--file', 'test.log', '--report', 'average'])
        assert args.file == ['test.log']
        assert args.report == 'average'
        assert args.date is None

    def test_parser_multiple_files(self):
        """Тест парсера с несколькими файлами."""
        parser = create_argument_parser()
        
        args = parser.parse_args(['--file', 'test1.log', 'test2.log', '--report', 'average'])
        assert args.file == ['test1.log', 'test2.log']

    def test_parser_with_date(self):
        """Тест парсера с аргументом даты."""
        parser = create_argument_parser()
        
        args = parser.parse_args(['--file', 'test.log', '--report', 'average', '--date', '2025-06-22'])
        assert args.date == '2025-06-22'

    def test_parser_missing_required_args(self):
        """Тест ошибки парсера, если аргументов недостаёт."""
        parser = create_argument_parser()
        
        with pytest.raises(SystemExit):
            parser.parse_args(['--file', 'test.log'])  # Missing --report
        
        with pytest.raises(SystemExit):
            parser.parse_args(['--report', 'average'])  # Missing --file

    def test_parser_invalid_report_type(self):
        """Тест ошибки парсера, если тип отчёта неправильный."""
        parser = create_argument_parser()
        
        with pytest.raises(SystemExit):
            parser.parse_args(['--file', 'test.log', '--report', 'invalid'])


class TestMainFunction:
    """Тест-кейсы для основной функции."""

    @patch('main.LogProcessor')
    @patch('main.ReportGenerator')
    @patch('builtins.print')
    def test_main_basic_flow(self, mock_print, mock_report_gen, mock_processor_class):
        """Тест базового исполнения основной функции."""
        # Setup mocks
        mock_processor = mock_processor_class.return_value
        mock_processor.logs = [{"url": "/api/test", "response_time": 0.5}]
        mock_report_gen.generate_average_report.return_value = [[0, "/api/test", 1, "0.500"]]
        
        with patch('sys.argv', ['main.py', '--file', 'test.log', '--report', 'average']):
            with patch('pathlib.Path.exists', return_value=True):
                main()
        
        # Verify processor was called
        mock_processor.load_files.assert_called_once_with(['test.log'])
        mock_report_gen.generate_average_report.assert_called_once()

    @patch('builtins.print')
    def test_main_nonexistent_file(self, mock_print):
        """Тест основной функции, если искомый файл не существует."""
        with patch('sys.argv', ['main.py', '--file', 'nonexistent.log', '--report', 'average']):
            with pytest.raises(SystemExit):
                main()

    @patch('main.LogProcessor')
    @patch('builtins.print')
    def test_main_no_logs_found(self, mock_print, mock_processor_class):
        """Тест основной функции, когда подходящие логи не найдены."""
        mock_processor = mock_processor_class.return_value
        mock_processor.logs = []
        
        with patch('sys.argv', ['main.py', '--file', 'test.log', '--report', 'average']):
            with patch('pathlib.Path.exists', return_value=True):
                main()
        
        mock_print.assert_called_with("Не найдено корректных записей в логах.")

    @patch('main.LogProcessor')
    @patch('builtins.print')
    def test_main_with_date_filter_no_results(self, mock_print, mock_processor_class):
        """Тест основной функции, когда фильтр даты ничего не возвращает."""
        mock_processor = mock_processor_class.return_value
        mock_processor.logs = [{"url": "/api/test", "response_time": 0.5}]
        
        # After date filtering, no logs remain
        def filter_side_effect(date_str):
            mock_processor.logs = []
        
        mock_processor.filter_by_date.side_effect = filter_side_effect
        
        with patch('sys.argv', ['main.py', '--file', 'test.log', '--report', 'average', '--date', '2025-06-22']):
            with patch('pathlib.Path.exists', return_value=True):
                main()
        
        mock_print.assert_called_with("Не найдено записей для даты: 2025-06-22")


class TestIntegration:
    """Интеграция тестов с использованием настоящих логов."""

    def test_integration_with_sample_data(self):
        
        sample_logs = [
            {"@timestamp": "2025-06-22T13:57:32+00:00", "url": "/api/homeworks/123", "response_time": 0.1},
            {"@timestamp": "2025-06-22T13:57:33+00:00", "url": "/api/homeworks/456", "response_time": 0.2},
            {"@timestamp": "2025-06-22T13:57:34+00:00", "url": "/api/context/789", "response_time": 0.05},
            {"@timestamp": "2025-06-22T13:57:35+00:00", "url": "/api/homeworks/123", "response_time": 0.15}
        ]
        
        # Create temporary log file
        log_content = '\n'.join(json.dumps(log) for log in sample_logs)
        
        with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.log') as f:
            f.write(log_content)
            f.flush()
            
            try:
                processor = LogProcessor()
                processor.load_files([f.name])
                
                assert len(processor.logs) == 4
                
                # Test report generation
                report_data = ReportGenerator.generate_average_report(processor.logs)
                
                # Should have 3 unique endpoints grouped
                assert len(report_data) == 3
                
                # Check that homeworks endpoint has highest count
                homeworks_reports = [r for r in report_data if 'homeworks' in r[1]]
                assert len(homeworks_reports) == 2  # Two different homework endpoints
                
            finally:
                if RUNNING_ON_WINDOWS:
                    f.close()
                os.unlink(f.name)


if __name__ == '__main__':
    pytest.main([__file__])