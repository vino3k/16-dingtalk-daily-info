#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
统一配置加载模块
负责加载 config.json 和 .env 文件，提供全局配置访问接口
"""

import os
import json
import logging
from typing import Any, Dict, Optional, List, Tuple

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 配置文件路径
CONFIG_FILE = os.path.join(PROJECT_ROOT, 'config.json')
ENV_FILE = os.path.join(PROJECT_ROOT, '.env')

# 全局配置缓存
_config: Optional[Dict[str, Any]] = None
_env_loaded: bool = False


def load_env_file(env_path: str = ENV_FILE) -> Dict[str, str]:
    """
    加载 .env 文件中的环境变量
    
    Args:
        env_path: .env 文件路径
        
    Returns:
        加载的环境变量字典
    """
    env_vars = {}
    
    if not os.path.exists(env_path):
        logging.debug(f".env 文件不存在: {env_path}")
        return env_vars
    
    try:
        with open(env_path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # 跳过注释和空行
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    # 移除引号和空白
                    value = value.strip().strip('"').strip("'")
                    key = key.strip()
                    # 设置环境变量（不覆盖已存在的）
                    os.environ.setdefault(key, value)
                    env_vars[key] = value
        
        logging.info(f"成功加载 {len(env_vars)} 个环境变量")
    except Exception as e:
        logging.warning(f"加载 .env 文件失败: {str(e)}")
    
    return env_vars


def load_config_file(config_path: str = CONFIG_FILE) -> Dict[str, Any]:
    """
    加载 config.json 配置文件
    
    Args:
        config_path: config.json 文件路径
        
    Returns:
        配置字典
    """
    if not os.path.exists(config_path):
        logging.error(f"配置文件不存在: {config_path}")
        return {}
    
    try:
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        logging.info(f"成功加载配置文件: {config_path}")
        return config
    except json.JSONDecodeError as e:
        logging.error(f"配置文件格式错误: {str(e)}")
        return {}
    except Exception as e:
        logging.error(f"加载配置文件失败: {str(e)}")
        return {}


def load_config(force_reload: bool = False) -> Dict[str, Any]:
    """
    加载所有配置（.env + config.json）
    
    Args:
        force_reload: 是否强制重新加载
        
    Returns:
        合并后的配置字典
    """
    global _config, _env_loaded
    
    if _config is not None and not force_reload:
        return _config
    
    # 1. 加载环境变量
    if not _env_loaded or force_reload:
        load_env_file()
        _env_loaded = True
    
    # 2. 加载 config.json
    base_config = load_config_file()
    
    # 3. 用环境变量覆盖可配置项
    config = override_with_env(base_config)
    
    _config = config
    return config


def override_with_env(config: Dict[str, Any]) -> Dict[str, Any]:
    """
    用环境变量覆盖配置项
    
    Args:
        config: 基础配置字典
        
    Returns:
        覆盖后的配置字典
    """
    # 爬虫配置
    if 'spider' in config:
        spider = config['spider']
        if 'TIME_RANGE_HOURS' in os.environ:
            spider['time_range_hours'] = int(os.environ['TIME_RANGE_HOURS'])
        if 'MAX_LINKS_PER_SITE' in os.environ:
            spider['max_links_per_site'] = int(os.environ['MAX_LINKS_PER_SITE'])
        if 'MAX_TOTAL_ITEMS' in os.environ:
            spider['max_total_items'] = int(os.environ['MAX_TOTAL_ITEMS'])
    
    # OCR 配置
    if 'ocr' in config:
        ocr = config['ocr']
        if 'PDF_SERVER_URL' in os.environ:
            ocr['server_url'] = os.environ['PDF_SERVER_URL']
    
    # 网络配置
    if 'network' in config:
        network = config['network']
        if 'REQUEST_TIMEOUT' in os.environ:
            network['timeout']['request'] = int(os.environ['REQUEST_TIMEOUT'])
    
    return config


def reload_config() -> Dict[str, Any]:
    """
    强制重新加载所有配置
    
    Returns:
        重新加载的配置字典
    """
    return load_config(force_reload=True)


# ========== 便捷访问函数 ==========

def get_config() -> Dict[str, Any]:
    """获取完整配置"""
    return load_config()


def get_section(section: str, default: Any = None) -> Any:
    """
    获取配置的某个部分
    
    Args:
        section: 配置节名称
        default: 默认值
        
    Returns:
        配置节内容
    """
    config = load_config()
    return config.get(section, default)


def get_nested(*keys: str, default: Any = None) -> Any:
    """
    获取嵌套配置项
    
    Args:
        *keys: 配置项路径，如 ('spider', 'time_range_hours')
        default: 默认值
        
    Returns:
        配置值
    """
    config = load_config()
    value = config
    for key in keys:
        if isinstance(value, dict):
            value = value.get(key)
        else:
            return default
        if value is None:
            return default
    return value


def get_env(key: str, default: Any = None) -> Any:
    """
    获取环境变量
    
    Args:
        key: 环境变量名
        default: 默认值
        
    Returns:
        环境变量值
    """
    # 确保环境变量已加载
    load_config()
    return os.environ.get(key, default)


# ========== 特定配置访问函数 ==========

def get_app_info() -> Dict[str, str]:
    """获取应用信息"""
    return get_section('app', {})


def get_spider_config() -> Dict[str, Any]:
    """获取爬虫配置"""
    return get_section('spider', {})


def get_network_config() -> Dict[str, Any]:
    """获取网络配置"""
    return get_section('network', {})


def get_ocr_config() -> Dict[str, Any]:
    """获取 OCR 配置"""
    return get_section('ocr', {})


def get_paths_config() -> Dict[str, str]:
    """获取路径配置"""
    paths = get_section('paths', {})
    # 将相对路径转换为绝对路径
    abs_paths = {}
    for key, value in paths.items():
        if isinstance(value, str) and not os.path.isabs(value):
            abs_paths[key] = os.path.join(PROJECT_ROOT, value)
        else:
            abs_paths[key] = value
    return abs_paths


def get_logging_config() -> Dict[str, Any]:
    """获取日志配置"""
    return get_section('logging', {})


def get_schedule_config() -> Dict[str, Any]:
    """获取定时任务配置"""
    return get_section('schedule', {})


def get_file_management_config() -> Dict[str, Any]:
    """获取文件管理配置"""
    return get_section('file_management', {})


# ========== 网站配置访问 ==========

def get_all_sites() -> List[Tuple[str, str]]:
    """
    获取所有网站配置列表
    
    Returns:
        [(名称, URL), ...]
    """
    sites_config = get_section('sites', {})
    result = []
    
    for site_key, site_info in sites_config.items():
        if 'categories' in site_info:
            for category in site_info['categories']:
                name = f"{site_info['name']}-{category['name']}"
                result.append((name, category['url']))
    
    return result


def get_simple_keywords() -> List[str]:
    """获取简单关键词列表"""
    keywords = get_section('keywords', {})
    return keywords.get('simple', [])


def get_full_keywords() -> List[str]:
    """获取完整关键词列表"""
    keywords = get_section('keywords', {})
    return keywords.get('full', [])


def get_headers() -> List[Dict[str, str]]:
    """获取请求头列表"""
    headers_config = get_section('headers', {})
    result = [headers_config.get('default', {})]
    result.extend(headers_config.get('alternatives', []))
    return result


def get_all_headers_flat() -> List[Dict[str, str]]:
    """获取扁平化的请求头列表"""
    return get_headers()


# ========== 便捷属性（兼容旧代码） ==========

class ConfigProxy:
    """配置代理类，提供属性访问方式"""
    
    def __getattr__(self, name: str) -> Any:
        config = load_config()
        if name in config:
            return config[name]
        raise AttributeError(f"配置项不存在: {name}")
    
    def __getitem__(self, name: str) -> Any:
        return self.__getattr__(name)


# 默认配置实例
CONFIG = ConfigProxy()


# ========== 初始化 ==========

def init_config() -> Dict[str, Any]:
    """
    初始化配置系统
    
    Returns:
        加载的配置字典
    """
    config = load_config()
    
    # 记录配置摘要（不包含敏感信息）
    app = config.get('app', {})
    spider = config.get('spider', {})
    
    logging.info(f"配置系统初始化成功")
    logging.info(f"  - 应用: {app.get('name', 'unknown')} v{app.get('version', '0.0.0')}")
    logging.info(f"  - 时间范围: {spider.get('time_range_hours', 24)} 小时")
    logging.info(f"  - 最大链接数: {spider.get('max_links_per_site', 5)}")
    logging.info(f"  - 最大条目数: {spider.get('max_total_items', 50)}")
    
    return config


# 注意：不在此处配置日志，由调用方（simple_scraper.py 等）通过 setup_logging() 配置
# 这样可以确保日志同时输出到控制台和文件，并支持按日自动分割

# 暴露一个配置日志的函数供调用方使用
def setup_logging(
    log_file: str = None, 
    level: str = 'INFO', 
    format_str: str = '%(asctime)s - %(levelname)s - %(message)s',
    when: str = 'midnight',
    interval: int = 1,
    backup_count: int = 30,
    encoding: str = 'utf-8'
):
    """
    配置日志系统，支持按日自动分割
    
    Args:
        log_file: 日志文件路径，如果为 None 则只输出到控制台
        level: 日志级别 (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        format_str: 日志格式
        when: 轮转时间单位 (S=秒, M=分, H=小时, D=天, midnight=午夜, w0-w6=星期几)
        interval: 轮转间隔，配合 when 使用
        backup_count: 保留的历史日志文件数量
        encoding: 日志文件编码
    """
    from logging.handlers import TimedRotatingFileHandler
    
    handlers = [logging.StreamHandler()]
    
    if log_file:
        log_dir = os.path.dirname(log_file)
        os.makedirs(log_dir, exist_ok=True)
        
        # 使用 TimedRotatingFileHandler 实现按日分割
        # when='midnight' 表示每天午夜轮转
        # interval=1 表示每 1 个时间单位（这里是每天）
        # backup_count 表示保留最近 N 天的日志
        file_handler = TimedRotatingFileHandler(
            filename=log_file,
            when=when,
            interval=interval,
            backupCount=backup_count,
            encoding=encoding,
            delay=False
        )
        # 设置后缀格式：日志文件会变成 scraper.log.2024-01-15
        file_handler.suffix = '%Y-%m-%d.log'
        handlers.append(file_handler)
    
    logging.basicConfig(
        level=getattr(logging, level),
        format=format_str,
        handlers=handlers,
        force=True  # 强制重新配置，覆盖之前的配置
    )


if __name__ == '__main__':
    # 测试配置加载
    print("=== 配置加载测试 ===")
    
    config = init_config()
    print(f"\n1. 应用信息: {get_app_info()}")
    print(f"\n2. 爬虫配置: {get_spider_config()}")
    print(f"\n3. 网络配置: {get_network_config()}")
    print(f"\n4. OCR配置: {get_ocr_config()}")
    print(f"\n5. 路径配置: {get_paths_config()}")
    
    sites = get_all_sites()
    print(f"\n6. 网站列表 ({len(sites)} 个):")
    for name, url in sites[:3]:
        print(f"   - {name}: {url[:60]}...")
    
    print(f"\n7. 简单关键词: {get_simple_keywords()[:5]}...")
    print(f"\n8. 完整关键词: {len(get_full_keywords())} 个")
    
    print("\n=== 测试完成 ===")