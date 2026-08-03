#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务调度器
- 每天 10:00 爬取知识产权新闻并发送到钉钉群
- 每 6 小时执行一次文件清理（将过期文件从 00_new_data 迁移到 01_old_data）
"""

import os
import time
import subprocess
import sys
from datetime import datetime, timedelta
import logging

# 导入配置模块
from config_loader import (
    init_config, get_config, get_schedule_config, get_paths_config,
    get_nested, setup_logging
)

# 初始化配置
init_config()

# 获取配置
config = get_config()
schedule_config = get_schedule_config()
paths_config = get_paths_config()

# 配置日志（使用 setup_logging 函数，支持按日自动分割）
logging_config = config.get('logging', {})
rotation_config = logging_config.get('rotation', {})
setup_logging(
    log_file=os.path.join(paths_config['logs_dir'], 'schedule_task.log'),
    level=logging_config.get('level', 'INFO'),
    format_str=logging_config.get('format', '%(asctime)s - %(levelname)s - %(message)s'),
    when=rotation_config.get('when', 'midnight'),
    interval=rotation_config.get('interval', 1),
    backup_count=rotation_config.get('backup_count', 30)
)
logger = logging.getLogger(__name__)

# 获取超时配置
CRAWLER_TIMEOUT = get_nested('network', 'timeout', 'crawler', default=3600)
DINGTALK_TIMEOUT = get_nested('network', 'timeout', 'dingtalk', default=300)

# 获取定时任务配置
EXECUTION_HOUR = schedule_config.get('execution_hour', 10)
EXECUTION_MINUTE = schedule_config.get('execution_minute', 0)
CHECK_INTERVAL = schedule_config.get('check_interval_seconds', 600)
MAX_RETRIES = schedule_config.get('max_retries_per_day', 3)
RETRY_INTERVAL = schedule_config.get('retry_interval_seconds', 1800)

# 文件清理配置
FILE_CLEANUP_INTERVAL_HOURS = 6  # 每 6 小时清理一次文件

# 获取当前Python解释器路径
CURRENT_PYTHON = sys.executable

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))


def run_subprocess(script_name, timeout, description):
    """
    运行子进程并记录输出
    
    Args:
        script_name: 脚本名称
        timeout: 超时时间（秒）
        description: 任务描述
    
    Returns:
        bool: 执行是否成功
    """
    logger.info(f"开始执行 {description} ({script_name})...")
    
    try:
        result = subprocess.run(
            [CURRENT_PYTHON, script_name],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        # 记录子进程输出（INFO 级别）
        if result.stdout:
            # 只记录最后几行，避免日志过长
            stdout_lines = result.stdout.strip().split('\n')
            logger.info(f"{description} 输出（最后 {min(20, len(stdout_lines))} 行）:")
            for line in stdout_lines[-20:]:
                if line.strip():
                    logger.info(f"  {line}")
        
        if result.returncode == 0:
            logger.info(f"{description} 执行成功")
            return True
        else:
            logger.error(f"{description} 执行失败（返回码: {result.returncode}）")
            if result.stderr:
                logger.error(f"{description} 错误输出:")
                for line in result.stderr.strip().split('\n')[-10:]:
                    if line.strip():
                        logger.error(f"  {line}")
            return False
            
    except subprocess.TimeoutExpired:
        logger.error(f"{description} 执行超时（{timeout}秒）")
        return False
    except Exception as e:
        logger.error(f"{description} 执行异常: {str(e)}")
        return False


def run_file_cleanup():
    """
    执行文件清理（独立进程）
    将过期文件从 00_new_data 迁移到 01_old_data
    """
    logger.info("=" * 60)
    logger.info("开始执行文件清理任务...")
    logger.info("=" * 60)
    
    success = run_subprocess(
        script_name="cleanup_files.py",
        timeout=300,  # 5分钟超时
        description="文件清理"
    )
    
    if success:
        logger.info("文件清理任务执行完成")
    else:
        logger.error("文件清理任务执行失败")
    
    return success


def run_crawler_and_send():
    """运行爬虫并发送到钉钉群"""
    logger.info("开始执行完整任务流程（爬取 + 发送）...")
    
    # 1. 先执行文件清理
    run_file_cleanup()
    
    # 2. 运行爬虫
    success = run_subprocess(
        script_name="simple_scraper.py",
        timeout=CRAWLER_TIMEOUT,
        description="爬虫任务"
    )
    
    if not success:
        logger.error("爬虫任务失败，跳过钉钉发送")
        return False
    
    # 3. 发送到钉钉群
    success = run_subprocess(
        script_name="send_dingtalk.py",
        timeout=DINGTALK_TIMEOUT,
        description="钉钉消息发送"
    )
    
    if success:
        logger.info("=" * 60)
        logger.info("完整任务流程执行成功！")
        logger.info("=" * 60)
    else:
        logger.error("钉钉消息发送失败")
    
    return success


def main():
    """主函数 - 定时调度"""
    logger.info("=" * 60)
    logger.info("定时任务调度器启动")
    logger.info(f"当前时间: {datetime.now()}")
    logger.info(f"计划执行时间: 每天 {EXECUTION_HOUR:02d}:{EXECUTION_MINUTE:02d}")
    logger.info(f"文件清理间隔: 每 {FILE_CLEANUP_INTERVAL_HOURS} 小时")
    logger.info(f"检查间隔: {CHECK_INTERVAL} 秒")
    logger.info("=" * 60)
    
    # 立即执行一次文件清理
    logger.info("启动后立即执行文件清理...")
    run_file_cleanup()
    
    # 立即执行一次完整任务（首次运行）
    logger.info("启动后立即执行一次完整任务...")
    run_crawler_and_send()
    
    # 记录状态
    last_execution_time = datetime.now()
    last_execution_date = last_execution_time.date()
    last_execution_success = True
    retry_count = 0
    max_retries = MAX_RETRIES
    
    last_file_cleanup_time = datetime.now()
    file_cleanup_interval = timedelta(hours=FILE_CLEANUP_INTERVAL_HOURS)
    
    logger.info("进入定时调度循环...")
    
    while True:
        try:
            now = datetime.now()
            
            # 1. 定期文件清理（每 6 小时一次）
            time_since_cleanup = now - last_file_cleanup_time
            if time_since_cleanup >= file_cleanup_interval:
                logger.info(f"距离上次文件清理已 {time_since_cleanup.total_seconds() / 3600:.1f} 小时，执行清理...")
                run_file_cleanup()
                last_file_cleanup_time = now
            
            # 2. 检查是否到了定时执行时间（放宽条件：在执行时间后的 10 分钟内都可以）
            target_time = now.replace(hour=EXECUTION_HOUR, minute=EXECUTION_MINUTE, second=0, microsecond=0)
            time_diff = now - target_time
            
            # 如果在执行时间后的 0-10 分钟内，且今天还没执行过
            if 0 <= time_diff.total_seconds() <= 600 and now.date() > last_execution_date:
                logger.info(f"到达定时执行时间（{EXECUTION_HOUR:02d}:{EXECUTION_MINUTE:02d}），执行任务...")
                success = run_crawler_and_send()
                last_execution_time = now
                last_execution_date = now.date()
                last_execution_success = success
                retry_count = 0 if success else 1
                
                if not success:
                    logger.warning(f"定时任务执行失败，将尝试重试（{retry_count}/{max_retries}）")
                else:
                    logger.info("定时任务执行成功")
                
                # 避免重复执行
                time.sleep(30)
                continue
            
            # 3. 异常监控：如果当天应该执行但还没执行（例如程序在执行时间后才启动）
            if now.hour >= EXECUTION_HOUR and now.date() > last_execution_date:
                logger.info("检测到当天还未执行任务，主动执行一次...")
                success = run_crawler_and_send()
                last_execution_time = now
                last_execution_date = now.date()
                last_execution_success = success
                retry_count = 0 if success else 1
                
                if not success:
                    logger.warning(f"主动执行失败，将尝试重试（{retry_count}/{max_retries}）")
                else:
                    logger.info("主动执行成功")
                
                continue
            
            # 4. 失败重试：如果当天执行失败，且还在重试次数内
            if (now.hour >= EXECUTION_HOUR and 
                now.date() == last_execution_date and 
                not last_execution_success and 
                retry_count < max_retries):
                
                # 重试间隔：每 30 分钟重试一次
                time_since_last = now - last_execution_time
                if time_since_last.total_seconds() >= RETRY_INTERVAL:
                    retry_count += 1
                    logger.warning(f"执行失败，开始第 {retry_count}/{max_retries} 次重试...")
                    
                    success = run_crawler_and_send()
                    last_execution_time = now
                    last_execution_success = success
                    
                    if success:
                        retry_count = 0
                        logger.info("重试成功！")
                    else:
                        logger.warning(f"重试失败，将在 {RETRY_INTERVAL} 秒后再次尝试")
            
            # 5. 健康检查（每 30 分钟）
            if now.minute % 30 == 0 and now.second < 10:
                logger.info(f"健康检查: 调度器运行正常（当前时间: {now.strftime('%Y-%m-%d %H:%M:%S')}）")
                logger.info(f"  - 上次执行: {last_execution_time} (成功: {last_execution_success})")
                logger.info(f"  - 上次文件清理: {last_file_cleanup_time}")
                logger.info(f"  - 重试次数: {retry_count}/{max_retries}")
            
            # 休眠等待
            time.sleep(CHECK_INTERVAL)
            
        except KeyboardInterrupt:
            logger.info("收到退出信号，调度器停止运行")
            break
        except Exception as e:
            logger.error(f"调度循环异常: {str(e)}")
            import traceback
            logger.error(f"错误堆栈: {traceback.format_exc()}")
            time.sleep(60)  # 出错后等待 60 秒再继续


if __name__ == '__main__':
    main()