#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
项目管理脚本 - 一键启动、停止、查看
"""

import os
import sys
import subprocess
import time
import psutil

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(PROJECT_DIR, 'venv', 'Scripts', 'python.exe')
MAIN_SCRIPT = os.path.join(PROJECT_DIR, 'schedule_task_simple.py')
PID_FILE = os.path.join(PROJECT_DIR, 'task.pid')
LOG_FILE = os.path.join(PROJECT_DIR, 'schedule.log')


def print_banner(title):
    print()
    print("=" * 48)
    print(f"        {title}")
    print("=" * 48)
    print()


def check_venv():
    if not os.path.exists(VENV_PYTHON):
        print_banner("错误")
        print("虚拟环境不存在，请先创建虚拟环境")
        print(f"路径: {VENV_PYTHON}")
        print()
        return False
    return True


def is_running():
    if os.path.exists(PID_FILE):
        with open(PID_FILE, 'r') as f:
            pid = f.read().strip()
        try:
            pid = int(pid)
            return psutil.pid_exists(pid)
        except:
            return False
    return False


def get_pid():
    if os.path.exists(PID_FILE):
        with open(PID_FILE, 'r') as f:
            return f.read().strip()
    return None


def start_task():
    print_banner("启动定时任务")
    
    if not check_venv():
        return
    
    if is_running():
        print(f"错误：任务已经在运行中 (PID: {get_pid()})")
        print()
        return
    
    print("启动定时任务...")
    os.chdir(PROJECT_DIR)
    
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    
    proc = subprocess.Popen(
        [VENV_PYTHON, MAIN_SCRIPT],
        stdout=open(LOG_FILE, 'w', encoding='utf-8'),
        stderr=subprocess.STDOUT,
        startupinfo=startupinfo
    )
    
    with open(PID_FILE, 'w') as f:
        f.write(str(proc.pid))
    
    time.sleep(2)
    
    if psutil.pid_exists(proc.pid):
        print(f"定时任务启动成功！")
        print(f"PID: {proc.pid}")
        print(f"日志文件: {LOG_FILE}")
    else:
        print("错误：启动失败，请查看日志文件")
        if os.path.exists(LOG_FILE):
            with open(LOG_FILE, 'r', encoding='utf-8') as f:
                print(f.read())
    print()


def stop_task():
    print_banner("停止定时任务")
    
    if not os.path.exists(PID_FILE):
        print("警告：未找到PID文件，尝试查找并终止Python进程")
    else:
        pid = get_pid()
        print(f"正在停止任务 (PID: {pid})...")
        try:
            os.kill(int(pid), 9)
        except:
            pass
        os.remove(PID_FILE)
    
    for proc in psutil.process_iter(['name', 'cmdline']):
        try:
            if proc.name().lower() == 'python.exe':
                cmdline = ' '.join(proc.cmdline())
                if 'schedule_task_simple.py' in cmdline or 'simple_scraper.py' in cmdline:
                    proc.kill()
                    print(f"已终止进程: {proc.pid}")
        except:
            pass
    
    print("定时任务已停止")
    print()


def status_task():
    print_banner("查看任务状态")
    
    if is_running():
        print("任务状态：运行中")
        print(f"PID: {get_pid()}")
        print()
        
        print("进程列表：")
        for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                if proc.name().lower() == 'python.exe':
                    cmdline = ' '.join(proc.cmdline())
                    if 'dingtalk' in cmdline.lower() or 'scraper' in cmdline.lower():
                        print(f"  PID: {proc.pid}, CMD: {cmdline[:80]}")
            except:
                pass
        
        print()
        if os.path.exists(LOG_FILE):
            print("最近日志：")
            print("-" * 48)
            try:
                with open(LOG_FILE, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    for line in lines[-20:]:
                        print(line.strip())
            except Exception as e:
                print(f"读取日志失败: {e}")
    else:
        print("任务状态：已停止")
    print()


def run_scraper():
    print_banner("立即运行爬虫")
    
    if not check_venv():
        return
    
    print("运行爬虫...")
    os.chdir(PROJECT_DIR)
    
    subprocess.run([VENV_PYTHON, os.path.join(PROJECT_DIR, 'simple_scraper.py')], check=True)
    
    print()
    print("爬虫运行完成")
    print()


def send_dingtalk():
    print_banner("发送钉钉消息")
    
    if not check_venv():
        return
    
    print("发送钉钉消息...")
    os.chdir(PROJECT_DIR)
    
    subprocess.run([VENV_PYTHON, os.path.join(PROJECT_DIR, 'send_dingtalk.py')], check=True)
    
    print()
    print("消息发送完成")
    print()


def show_usage():
    print_banner("项目管理脚本")
    print("用法: python manage.py [命令]")
    print()
    print("命令列表:")
    print("   start     - 启动定时任务")
    print("   stop      - 停止定时任务")
    print("   status    - 查看任务状态和日志")
    print("   run       - 立即运行爬虫")
    print("   send      - 发送钉钉消息")
    print()
    print("示例:")
    print("   python manage.py start")
    print("   python manage.py stop")
    print("   python manage.py status")
    print("   python manage.py run")
    print("   python manage.py send")
    print()


def main():
    if len(sys.argv) < 2:
        show_usage()
        return
    
    command = sys.argv[1].lower()
    
    if command == 'start':
        start_task()
    elif command == 'stop':
        stop_task()
    elif command == 'status':
        status_task()
    elif command == 'run':
        run_scraper()
    elif command == 'send':
        send_dingtalk()
    else:
        print(f"未知命令: {command}")
        show_usage()


if __name__ == '__main__':
    main()