"""
日志配置模块

提供统一的日志配置，支持同时输出到控制台和文件。
支持日志轮转、不同日志级别等功能。
"""

import logging
import os
from logging.handlers import RotatingFileHandler, TimedRotatingFileHandler
from pathlib import Path
from typing import Optional
from datetime import datetime


def setup_logging(
    log_dir: Optional[str] = None,
    log_file: Optional[str] = None,
    log_level: str = "INFO",
    console_level: Optional[str] = None,
    max_bytes: int = 10 * 1024 * 1024,  # 10MB
    backup_count: int = 5,
    use_timed_rotation: bool = True,
    rotation_when: str = "midnight",
    rotation_interval: int = 1,
    format_string: Optional[str] = None,
) -> None:
    """
    配置日志系统，同时输出到控制台和文件
    
    Args:
        log_dir: 日志文件目录，默认为项目根目录下的 logs 文件夹
        log_file: 日志文件名，默认为按日期命名的文件（如：molt-py-2026-02-06.log）
        log_level: 文件日志级别（DEBUG, INFO, WARNING, ERROR, CRITICAL）
        console_level: 控制台日志级别，如果为 None 则使用 log_level
        max_bytes: 单个日志文件最大大小（字节），仅在 use_timed_rotation=False 时使用
        backup_count: 保留的备份文件数量
        use_timed_rotation: 是否使用时间轮转（按天），True 使用时间轮转，False 使用大小轮转
        rotation_when: 时间轮转的时间点（'S', 'M', 'H', 'D', 'W0'-'W6', 'midnight'）
        rotation_interval: 轮转间隔（天数）
        format_string: 自定义日志格式字符串，如果为 None 则使用默认格式
    """
    # 确定日志目录
    if log_dir is None:
        # 默认使用项目根目录下的 logs 文件夹
        project_root = Path(__file__).parent.parent
        log_dir = project_root / "logs"
    else:
        log_dir = Path(log_dir)
    
    # 确保日志目录存在
    log_dir.mkdir(parents=True, exist_ok=True)
    
    # 确定日志文件名
    if log_file is None:
        # 默认使用日期命名的文件
        date_str = datetime.now().strftime("%Y-%m-%d")
        log_file = f"molt-py-{date_str}.log"
    
    log_path = log_dir / log_file
    
    # 转换日志级别
    numeric_level = getattr(logging, log_level.upper(), logging.INFO)
    console_numeric_level = getattr(logging, (console_level or log_level).upper(), numeric_level)
    
    # 设置日志格式
    if format_string is None:
        format_string = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    
    formatter = logging.Formatter(format_string, datefmt='%Y-%m-%d %H:%M:%S')
    
    # 获取根 logger
    root_logger = logging.getLogger()
    root_logger.setLevel(min(numeric_level, console_numeric_level))
    
    # 清除现有的处理器
    root_logger.handlers.clear()
    
    # 1. 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(console_numeric_level)
    console_handler.setFormatter(formatter)
    root_logger.addHandler(console_handler)
    
    # 2. 文件处理器（带轮转）
    if use_timed_rotation:
        # 使用时间轮转（按天）
        file_handler = TimedRotatingFileHandler(
            filename=str(log_path),
            when=rotation_when,
            interval=rotation_interval,
            backupCount=backup_count,
            encoding='utf-8',
        )
        # 设置文件名后缀格式
        file_handler.suffix = "%Y-%m-%d"
    else:
        # 使用大小轮转
        file_handler = RotatingFileHandler(
            filename=str(log_path),
            maxBytes=max_bytes,
            backupCount=backup_count,
            encoding='utf-8',
        )
    
    file_handler.setLevel(numeric_level)
    file_handler.setFormatter(formatter)
    root_logger.addHandler(file_handler)
    
    # 记录日志配置信息
    root_logger.info(f"日志系统已初始化")
    root_logger.info(f"日志文件: {log_path}")
    root_logger.info(f"文件日志级别: {log_level}")
    root_logger.info(f"控制台日志级别: {console_level or log_level}")
    root_logger.info(f"日志轮转方式: {'时间轮转' if use_timed_rotation else '大小轮转'}")


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    获取指定名称的 logger
    
    Args:
        name: logger 名称，通常使用 __name__，如果为 None 则返回根 logger
    
    Returns:
        logging.Logger 实例
    """
    return logging.getLogger(name)


# 便捷函数：使用默认配置快速设置日志
def setup_default_logging(log_dir: Optional[str] = None) -> None:
    """
    使用默认配置快速设置日志系统
    
    Args:
        log_dir: 日志文件目录，默认为项目根目录下的 logs 文件夹
    """
    setup_logging(
        log_dir=log_dir,
        log_level="INFO",
        console_level="INFO",
        use_timed_rotation=True,
    )

