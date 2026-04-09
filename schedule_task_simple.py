#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务：每天早上8点爬取知识产权新闻并发送到钉钉群
"""

import os
import time
import subprocess
import sys
from datetime import datetime, timedelta

# 获取当前Python解释器路径
CURRENT_PYTHON = sys.executable

# 项目根目录
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))

# 执行爬虫并发送到钉钉群
def run_crawler_and_send():
    print(f"[{datetime.now()}] 开始执行爬虫任务...")
    
    try:
        # 1. 运行爬虫
        print("正在运行爬虫...")
        crawler_result = subprocess.run(
            [CURRENT_PYTHON, "simple_scraper.py"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        
        if crawler_result.returncode == 0:
            print("爬虫执行成功")
            print(crawler_result.stdout)
            
            # 检查是否保存成功
            if "文件保存失败" in crawler_result.stdout:
                print("爬虫保存文件失败，跳过钉钉发送")
                return
        else:
            print("爬虫执行失败")
            print(crawler_result.stderr)
            return
        
        # 2. 发送到钉钉群
        print("正在发送到钉钉群...")
        send_result = subprocess.run(
            [CURRENT_PYTHON, "send_dingtalk.py"],
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True
        )
        
        if send_result.returncode == 0:
            print("钉钉消息发送成功")
            print(send_result.stdout)
        else:
            print("钉钉消息发送失败")
            print(send_result.stderr)
            return
        
        print(f"[{datetime.now()}] 任务执行完成")
        
    except Exception as e:
        print(f"执行任务时出错: {str(e)}")
    finally:
        # 释放内存
        import gc
        gc.collect()
        print(f"[{datetime.now()}] 内存释放完成")

# 主函数
def main():
    print("启动定时任务调度器...")
    print(f"当前时间: {datetime.now()}")
    
    # 立即执行一次测试
    print("立即执行一次测试...")
    run_crawler_and_send()
    
    # 记录上次执行时间和状态
    last_execution_time = datetime.now()
    last_execution_success = True
    
    # 持续运行
    while True:
        try:
            now = datetime.now()
            print(f"[{now}] 检查执行时间...")
            
            # 检查是否到了执行时间（每天早上10点）
            if now.hour == 10 and now.minute == 0 and now.second < 10:
                print(f"[{now}] 执行定时任务...")
                try:
                    run_crawler_and_send()
                    last_execution_time = now
                    last_execution_success = True
                except Exception as e:
                    print(f"[{now}] 定时任务执行失败: {str(e)}")
                    last_execution_success = False
                # 避免重复执行
                time.sleep(60)
            
            # 异常监控：如果到了时间没有执行或者执行失败，主动执行一次
            # 检查条件：
            # 1. 当前时间已经过了10点
            # 2. 今天还没有执行过任务
            # 3. 或者上次执行失败
            today = now.date()
            last_execution_date = last_execution_time.date()
            
            if now.hour >= 10 and today > last_execution_date:
                print(f"[{now}] 发现今天还没有执行任务，主动执行一次...")
                try:
                    run_crawler_and_send()
                    last_execution_time = now
                    last_execution_success = True
                except Exception as e:
                    print(f"[{now}] 主动执行任务失败: {str(e)}")
                    last_execution_success = False
            
            elif now.hour >= 10 and today == last_execution_date and not last_execution_success:
                print(f"[{now}] 发现今天任务执行失败，重新执行一次...")
                try:
                    run_crawler_and_send()
                    last_execution_time = now
                    last_execution_success = True
                except Exception as e:
                    print(f"[{now}] 重新执行任务失败: {str(e)}")
                    last_execution_success = False
            
            time.sleep(600)  # 每10分钟检查一次
        except Exception as e:
            print(f"执行检查时出错: {str(e)}")
            # 出错后短暂休眠，避免无限循环
            time.sleep(60)

if __name__ == '__main__':
    main()
