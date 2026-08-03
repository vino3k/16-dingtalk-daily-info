#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件清理脚本
独立运行，将 00_new_data 目录中超过 24 小时的文件移动到 01_old_data 目录

使用方法：
    python cleanup_files.py
"""

import os
import sys
import re
import json
import shutil
import logging
from datetime import datetime

# 添加项目根目录到 Python 路径
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

# 导入配置模块
from config_loader import init_config, get_config, get_paths_config, setup_logging

# 初始化配置
init_config()
config = get_config()
paths_config = get_paths_config()

# 配置日志（使用配置文件中的日志设置，支持按日自动分割）
logging_config = config.get('logging', {})
rotation_config = logging_config.get('rotation', {})
setup_logging(
    log_file=os.path.join(paths_config['logs_dir'], 'file_cleanup.log'),
    level=logging_config.get('level', 'INFO'),
    format_str=logging_config.get('format', '%(asctime)s - %(levelname)s - %(message)s'),
    when=rotation_config.get('when', 'midnight'),
    interval=rotation_config.get('interval', 1),
    backup_count=rotation_config.get('backup_count', 30)
)
logger = logging.getLogger(__name__)


def cleanup_files():
    """
    清理过期文件：将 00_new_data 目录中超过 24 小时的文件移动到 01_old_data 目录
    """
    logger.info("=" * 60)
    logger.info("开始执行文件清理任务")
    logger.info(f"当前时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 60)
    
    # 定义目录路径
    new_data_dir = os.path.join(PROJECT_ROOT, '00_new_data')
    old_data_dir = os.path.join(PROJECT_ROOT, '01_old_data')
    
    # 定义等级目录
    level_dirs = {
        '🔥 一级重磅': '01_first_level',
        '📊 二级商机': '02_second_level',
        '🔍 三级参考': '03_third_level'
    }
    
    # 确保目录存在
    os.makedirs(new_data_dir, exist_ok=True)
    os.makedirs(old_data_dir, exist_ok=True)
    for dir_name in level_dirs.values():
        os.makedirs(os.path.join(old_data_dir, dir_name), exist_ok=True)
    
    # 获取当前时间
    now = datetime.now()
    
    # 列出 00_new_data 目录中的文件
    try:
        files = os.listdir(new_data_dir)
    except Exception as e:
        logger.error(f"无法列出目录 {new_data_dir}: {str(e)}")
        return
    
    logger.info(f"00_new_data 目录中有 {len(files)} 个文件")
    
    if len(files) == 0:
        logger.info("没有需要清理的文件")
        return
    
    moved_count = 0
    skip_count = 0
    error_count = 0
    
    for filename in files:
        file_path = os.path.join(new_data_dir, filename)
        
        # 跳过非文件项
        if not os.path.isfile(file_path):
            continue
        
        # 计算文件时间
        file_time = None
        time_source = 'unknown'
        
        # 方法 1: 从文件名提取时间（格式：article_YYYYMMDDHHMMSS.json）
        filename_pattern = r'article_(\d{14})\.json'
        match = re.search(filename_pattern, filename)
        if match:
            try:
                timestamp_str = match.group(1)
                file_time = datetime.strptime(timestamp_str, '%Y%m%d%H%M%S')
                time_source = 'filename'
                logger.debug(f"从文件名提取时间: {timestamp_str} -> {file_time}")
            except ValueError as e:
                logger.warning(f"无法从文件名解析时间戳 {filename}: {str(e)}")
        
        # 方法 2: 使用文件的 mtime（仅作为后备）
        if file_time is None:
            try:
                file_time = datetime.fromtimestamp(os.path.getmtime(file_path))
                time_source = 'mtime'
                logger.debug(f"使用文件修改时间: {file_time}")
            except Exception as e:
                logger.error(f"无法获取文件时间 {filename}: {str(e)}")
                error_count += 1
                continue
        
        # 计算时间差
        time_diff = now - file_time
        time_diff_hours = time_diff.total_seconds() / 3600
        
        logger.info(f"文件: {filename}")
        logger.info(f"  - 时间来源: {time_source}")
        logger.info(f"  - 文件时间: {file_time.strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"  - 时间差: {time_diff_hours:.2f} 小时")
        
        # 判断是否超过 24 小时
        if time_diff.total_seconds() > 24 * 60 * 60:
            logger.info(f"  ✓ 文件已超过 24 小时，准备移动")
            
            # 读取文件中的 category 字段
            category = '🔍 三级参考'  # 默认等级
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    category = data.get('category', '🔍 三级参考')
                    logger.info(f"  - 文件类别: {category}")
            except Exception as e:
                logger.warning(f"  - 读取类别失败，使用默认值: {str(e)}")
            
            # 确定目标目录
            dir_name = level_dirs.get(category, '03_third_level')
            target_dir = os.path.join(old_data_dir, dir_name)
            dest_path = os.path.join(target_dir, filename)
            
            # 如果目标文件已存在，添加时间戳后缀
            if os.path.exists(dest_path):
                dest_path = os.path.join(
                    target_dir,
                    f"{filename.replace('.json', '')}_{now.strftime('%Y%m%d%H%M%S')}.json"
                )
                logger.info(f"  - 目标文件已存在，重命名为: {os.path.basename(dest_path)}")
            
            # 移动文件
            try:
                shutil.move(file_path, dest_path)
                logger.info(f"  ✓ 成功移动到: {dir_name}/{os.path.basename(dest_path)}")
                moved_count += 1
            except Exception as e:
                logger.error(f"  ✗ 移动失败: {str(e)}")
                error_count += 1
        else:
            logger.info(f"  ✗ 文件未超过 24 小时，跳过")
            skip_count += 1
    
    # 输出统计
    logger.info("=" * 60)
    logger.info("文件清理任务完成")
    logger.info(f"  - 成功移动: {moved_count} 个文件")
    logger.info(f"  - 跳过（未过期）: {skip_count} 个文件")
    logger.info(f"  - 错误: {error_count} 个文件")
    logger.info("=" * 60)


if __name__ == '__main__':
    try:
        cleanup_files()
        print("\n✓ 文件清理任务执行完成")
    except Exception as e:
        logger.error(f"文件清理任务执行失败: {str(e)}")
        import traceback
        logger.error(traceback.format_exc())
        print(f"\n✗ 文件清理任务执行失败: {str(e)}")
        sys.exit(1)