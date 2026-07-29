#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务：每天早上10点爬取知识产权新闻并发送到钉钉群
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
    get_nested
)

# 初始化配置
init_config()

# 获取配置
config = get_config()
schedule_config = get_schedule_config()
paths_config = get_paths_config()

# 配置日志
logging.basicConfig(
    level=getattr(logging, config.get('logging', {}).get('level', 'INFO')),
    format=config.get('logging', {}).get('format', '%(asctime)s - %(levelname)s - %(message)s'),
    handlers=[
        logging.FileHandler(os.path.join(paths_config['logs_dir'], 'schedule_task.log')),
        logging.StreamHandler()
    ]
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

# 获取当前Python解释器路径
CURRENT_PYTHON = sys.executable

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 执行爬虫并发送到钉钉群
def run_crawler_and_send():
    logger.info("开始执行爬虫任务...")
    
    try:
        # 1. 运行爬虫
        logger.info("正在运行爬虫...")
        crawler_result = subprocess.run(
            [CURRENT_PYTHON, "simple_scraper.py"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=CRAWLER_TIMEOUT
        )
        
        if crawler_result.returncode == 0:
            logger.info("爬虫执行成功")
            logger.debug(crawler_result.stdout)
            
            # 检查是否保存成功
            if "文件保存失败" in crawler_result.stdout:
                logger.warning("爬虫保存文件失败，跳过钉钉发送")
                return False
        else:
            logger.error("爬虫执行失败")
            logger.error(crawler_result.stderr)
            return False
        
        # 2. 发送到钉钉群
        logger.info("正在发送到钉钉群...")
        send_result = subprocess.run(
            [CURRENT_PYTHON, "send_dingtalk.py"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=DINGTALK_TIMEOUT
        )
        
        if send_result.returncode == 0:
            logger.info("钉钉消息发送成功")
            logger.debug(send_result.stdout)
        else:
            logger.error("钉钉消息发送失败")
            logger.error(send_result.stderr)
            return False
        
        logger.info("任务执行完成")
        return True
        
    except subprocess.TimeoutExpired:
        logger.error("任务执行超时")
        return False
    except Exception as e:
        logger.error(f"执行任务时出错: {str(e)}")
        return False
    finally:
        # 释放内存
        import gc
        gc.collect()
        logger.info("内存释放完成")

# 主函数
def main():
    logger.info("启动定时任务调度器...")
    logger.info(f"当前时间: {datetime.now()}")
    
    # 立即执行一次测试
    logger.info("立即执行一次测试...")
    run_crawler_and_send()
    
    # 记录上次执行时间、状态和重试次数
    last_execution_time = datetime.now()
    last_execution_success = True
    retry_count = 0
    max_retries = MAX_RETRIES
    
    # 持续运行
    while True:
        try:
            now = datetime.now()
            logger.info(f"检查执行时间: {now}")
            
            # 健康检查
            if now.minute % 30 == 0 and now.second < 10:
                logger.info("健康检查: 定时任务调度器运行正常")
            
            # 检查是否到了执行时间
            if now.hour == EXECUTION_HOUR and now.minute == EXECUTION_MINUTE and now.second < 10:
                logger.info("执行定时任务...")
                success = run_crawler_and_send()
                last_execution_time = now
                last_execution_success = success
                if not success:
                    retry_count = 1
                    logger.warning(f"定时任务执行失败，开始重试 (1/{max_retries})")
                else:
                    retry_count = 0
                    logger.info("定时任务执行成功，重置重试次数")
                # 避免重复执行
                time.sleep(10)
            
            # 异常监控：如果到了时间没有执行或者执行失败，主动执行一次
            today = now.date()
            last_execution_date = last_execution_time.date()
            
            # 检查是否需要主动执行
            if now.hour >= EXECUTION_HOUR and today > last_execution_date:
                logger.info("发现今天还没有执行任务，主动执行一次...")
                success = run_crawler_and_send()
                last_execution_time = now
                last_execution_success = success
                if not success:
                    retry_count = 1
                    logger.warning(f"主动执行任务失败，开始重试 (1/{max_retries})")
                else:
                    retry_count = 0
                    logger.info("主动执行任务成功，重置重试次数")
            
            # 检查是否需要重新执行失败的任务
            elif now.hour >= EXECUTION_HOUR and today == last_execution_date and not last_execution_success:
                if retry_count < max_retries:
                    retry_count += 1
                    logger.warning(f"发现今天任务执行失败，重新执行一次 ({retry_count}/{max_retries})...")
                    success = run_crawler_and_send()
                    last_execution_success = success
                    if success:
                        retry_count = 0
                        logger.info("重新执行任务成功，重置重试次数")
                    else:
                        logger.warning(f"重新执行任务失败，等待下次重试 ({retry_count}/{max_retries})")
                        # 增加重试间隔，避免短时间内频繁重试
                        time.sleep(RETRY_INTERVAL)
                else:
                    logger.error(f"已达到最大重试次数 ({max_retries}/{max_retries})，今天不再重试")
            
            time.sleep(CHECK_INTERVAL)
        except Exception as e:
            logger.error(f"执行检查时出错: {str(e)}")
            # 出错后短暂休眠，避免无限循环
            time.sleep(60)

if __name__ == '__main__':
    main()
