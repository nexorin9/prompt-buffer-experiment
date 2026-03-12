"""
Logging module for context testing
"""

import logging
import os
from datetime import datetime
from typing import Optional, Dict, Any, List, Union
from enum import Enum
from dataclasses import dataclass
import json


class LogLevel(Enum):
    """日志级别枚举"""
    DEBUG = logging.DEBUG
    INFO = logging.INFO
    WARNING = logging.WARNING
    ERROR = logging.ERROR
    CRITICAL = logging.CRITICAL


@dataclass
class LogEntry:
    """日志条目"""
    timestamp: str
    level: str
    message: str
    context: Optional[Dict[str, Any]] = None
    module: str = ""


# 全局日志器缓存
_logger_cache: Dict[str, logging.Logger] = {}


def get_logger(
    name: str = "context_test",
    level: Union[int, LogLevel, str] = logging.INFO,
    log_file: Optional[str] = None,
    use_json: bool = False,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5
) -> logging.Logger:
    """
    获取配置好的 logger 实例（支持缓存）

    :param name: logger 名称
    :param level: 日志级别（整数、LogLevel 枚举或字符串）
    :param log_file: 日志文件路径（可选）
    :param use_json: 是否使用 JSON 格式输出
    :param max_bytes: 单个日志文件最大字节数（轮转）
    :param backup_count: 保留的日志文件数量
    :return: logging.Logger 实例
    """
    # 使用缓存的 logger
    if name in _logger_cache:
        return _logger_cache[name]

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG)  # 设置为最低级别，由 handler 控制

    # 清除已有的 handler
    logger.handlers.clear()

    # 转换日志级别
    if isinstance(level, LogLevel):
        level = level.value
    elif isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)

    # 格式化器
    if use_json:
        formatter = JsonFormatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
    else:
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

    # 控制台 handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # 文件 handler（如果指定了 log_file）
    if log_file:
        os.makedirs(os.path.dirname(log_file), exist_ok=True)

        # 使用 RotatingFileHandler 避免日志文件过大
        file_handler = logging.handlers.RotatingFileHandler(
            log_file,
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8'
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    # 缓存 logger
    _logger_cache[name] = logger

    return logger


def set_log_level(logger: logging.Logger, level: Union[int, LogLevel, str]) -> None:
    """
    设置 logger 的日志级别

    :param logger: Logger 实例
    :param level: 新的日志级别
    """
    if isinstance(level, LogLevel):
        level = level.value
    elif isinstance(level, str):
        level = getattr(logging, level.upper(), logging.INFO)

    logger.setLevel(level)

    # 同时更新所有 handler
    for handler in logger.handlers:
        handler.setLevel(level)


def get_all_logs(logger: logging.Logger, n: int = 100) -> List[LogEntry]:
    """
    获取 logger 的最后 N 条日志（从内存中）

    :param logger: Logger 实例
    :param n: 获取的日志条数
    :return: LogEntry 列表
    """
    # 注意：Python 的 logging 不直接支持获取历史日志
    # 这里返回一个空列表，实际使用时可以结合自定义 handler
    return []


class JsonFormatter(logging.Formatter):
    """JSON 格式的日志格式化器"""

    def format(self, record: logging.LogRecord) -> str:
        """将日志记录格式化为 JSON 字符串"""
        log_data = {
            "timestamp": self.formatTime(record),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "logger": record.name,
        }

        # 添加异常信息（如果有）
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # 添加自定义 sift
        if hasattr(record, "sift"):
            log_data["sift"] = record.sift

        return json.dumps(log_data, ensure_ascii=False)


def log_test_start(logger: logging.Logger, test_name: str, context_size: int):
    """记录测试开始"""
    logger.info(f"=== Test '{test_name}' started (context_size: {context_size} tokens) ===")


def log_test_end(logger: logging.Logger, test_name: str, duration: float, success: bool):
    """记录测试结束"""
    status = "PASSED" if success else "FAILED"
    logger.info(f"=== Test '{test_name}' {status} (duration: {duration:.2f}s) ===")


def log_token_stats(logger: logging.Logger, input_tokens: int, output_tokens: int):
    """记录 token 使用统计"""
    logger.info(f"Token usage - Input: {input_tokens}, Output: {output_tokens}, Total: {input_tokens + output_tokens}")


def log_error(logger: logging.Logger, error_message: str, context: Optional[Dict] = None):
    """记录错误"""
    if context:
        context_str = " | ".join(f"{k}: {v}" for k, v in context.items())
        logger.error(f"{error_message} | Context: {context_str}")
    else:
        logger.error(error_message)


def log_summary(logger: logging.Logger, results: Dict):
    """记录测试摘要"""
    total = len(results.get("tests", []))
    passed = sum(1 for r in results.get("tests", []) if r.get("success"))
    logger.info(f"=== Summary: {passed}/{total} tests passed ===")
