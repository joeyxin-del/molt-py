# 日志配置模块

这个模块提供了统一的日志配置功能，支持将日志同时输出到控制台和文件。

## 功能特性

- ✅ 同时输出到控制台和文件
- ✅ 日志轮转（按日期或按大小）
- ✅ 可配置的日志级别
- ✅ 自动创建日志目录
- ✅ 支持 UTF-8 编码

## 快速开始

### 基本使用

```python
from util.logging_config import setup_default_logging, get_logger

# 使用默认配置初始化日志
setup_default_logging()

# 获取 logger
logger = get_logger(__name__)

# 使用 logger
logger.info("这是一条信息日志")
logger.error("这是一条错误日志")
```

### 自定义配置

```python
from util.logging_config import setup_logging, get_logger

# 自定义配置
setup_logging(
    log_dir="./logs",              # 日志目录
    log_file="my-app.log",         # 日志文件名
    log_level="DEBUG",             # 文件日志级别
    console_level="INFO",          # 控制台日志级别
    use_timed_rotation=True,       # 使用时间轮转（按天）
    backup_count=7,               # 保留7天的日志
)

logger = get_logger(__name__)
logger.debug("调试信息")
```

## 配置参数说明

### setup_logging 参数

| 参数 | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `log_dir` | str | `项目根目录/logs` | 日志文件目录 |
| `log_file` | str | `molt-py-YYYY-MM-DD.log` | 日志文件名 |
| `log_level` | str | `"INFO"` | 文件日志级别 |
| `console_level` | str | `None` (使用 log_level) | 控制台日志级别 |
| `max_bytes` | int | `10 * 1024 * 1024` | 单个日志文件最大大小（字节） |
| `backup_count` | int | `5` | 保留的备份文件数量 |
| `use_timed_rotation` | bool | `True` | 是否使用时间轮转 |
| `rotation_when` | str | `"midnight"` | 时间轮转的时间点 |
| `rotation_interval` | int | `1` | 轮转间隔（天数） |
| `format_string` | str | `None` (使用默认格式) | 自定义日志格式 |

### 日志级别

支持的日志级别（从低到高）：
- `DEBUG`: 调试信息
- `INFO`: 一般信息
- `WARNING`: 警告信息
- `ERROR`: 错误信息
- `CRITICAL`: 严重错误

## 日志文件位置

默认情况下，日志文件保存在项目根目录下的 `logs` 文件夹中：

```
molt-py/
├── logs/
│   ├── molt-py-2026-02-06.log
│   ├── molt-py-2026-02-05.log
│   └── ...
├── util/
│   └── logging_config.py
└── ...
```

## 使用示例

### 示例 1: 在 CLI 中使用

```python
# moltpy/cli.py
from util.logging_config import setup_default_logging

def main():
    setup_default_logging()
    # ... 其他代码
```

### 示例 2: 在 Gateway 中使用

```python
# moltpy/gateway.py
from util.logging_config import setup_logging, get_logger

# 初始化日志
setup_logging(
    log_level="INFO",
    console_level="DEBUG",  # 控制台显示更详细的信息
)

logger = get_logger(__name__)
logger.info("Gateway 启动")
```

### 示例 3: 自定义日志格式

```python
from util.logging_config import setup_logging

setup_logging(
    format_string='%(asctime)s [%(levelname)8s] %(name)s: %(message)s',
    log_level="DEBUG",
)
```

## 注意事项

1. 日志目录会自动创建，无需手动创建
2. 使用时间轮转时，日志文件会自动按日期命名
3. 使用大小轮转时，当日志文件超过 `max_bytes` 时会自动创建新文件
4. 建议在生产环境中将 `log_level` 设置为 `INFO` 或 `WARNING`，避免日志文件过大

