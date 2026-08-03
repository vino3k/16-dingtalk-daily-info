#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
立即发送知识产权新闻到钉钉群
"""

import os
import json
import requests
import time
import logging

# 导入统一配置模块
from config_loader import (
    init_config, get_config, get_paths_config, get_nested,
    get_env, setup_logging
)

# 初始化配置系统
init_config()

# 获取配置
config = get_config()
paths_config = get_paths_config()

# 配置日志（使用 setup_logging 函数，支持按日自动分割）
logging_config = config.get('logging', {})
rotation_config = logging_config.get('rotation', {})
setup_logging(
    log_file=os.path.join(paths_config['logs_dir'], 'send_dingtalk.log'),
    level=logging_config.get('level', 'INFO'),
    format_str=logging_config.get('format', '%(asctime)s - %(levelname)s - %(message)s'),
    when=rotation_config.get('when', 'midnight'),
    interval=rotation_config.get('interval', 1),
    backup_count=rotation_config.get('backup_count', 30)
)
logger = logging.getLogger(__name__)

# 从环境变量获取钉钉机器人Webhook URL
# 优先级：环境变量 > .env 文件 > 默认值
DINGTALK_WEBHOOK = get_env(
    'DINGTALK_WEBHOOK', 
    'https://oapi.dingtalk.com/robot/send?access_token=CHANGE_ME'
)

# 获取请求超时配置
REQUEST_TIMEOUT = get_nested('network', 'timeout', 'dingtalk', default=300)

# 获取数据文件路径
DATA_FILE_PATH = os.path.join(paths_config['data_dir'], 'daily.json')

def check_config():
    """检查配置是否完整"""
    if 'CHANGE_ME' in DINGTALK_WEBHOOK:
        logger.error("钉钉 Webhook 未配置！")
        logger.error("请在 .env 文件中设置 DINGTALK_WEBHOOK 环境变量")
        logger.error("或使用环境变量: export DINGTALK_WEBHOOK='your_webhook_url'")
        return False
    return True

# 读取 daily.json 文件
def read_daily_json():
    try:
        with open(DATA_FILE_PATH, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return data
    except Exception as e:
        logger.error(f"读取文件失败: {str(e)}")
        return None

# 构建钉钉消息内容
def build_dingtalk_message(data):
    if not data:
        return None
    
    items = data.get('items', [])
    generated_at = data.get('generated_at', '未知时间')
    
    # 构建消息内容
    message = f"【知识产权每日资讯】\n生成时间：{generated_at}\n\n"
    
    if not items:
        message += "今日暂无符合条件的知识产权新闻\n"
        message += "请检查网站是否有更新或调整关键词设置"
    else:
        for i, item in enumerate(items, 1):
            source = item.get('source', '未知来源')
            title = item.get('title', '无标题')
            link = item.get('link', '#')
            date = item.get('date', '未知日期')
            category = item.get('category', '未分类')
            
            message += f"{i}. {category} - {source}\n"
            message += f"标题：{title}\n"
            message += f"日期：{date}\n"
            message += f"链接：{link}\n\n"
    
    return message

# 发送钉钉消息到指定群聊
def send_dingtalk_message(message):
    if not message:
        logger.warning("没有消息内容")
        return False
    
    # 构建钉钉机器人消息格式
    ding_message = {
        "msgtype": "text",
        "text": {
            "content": message
        }
    }
    
    try:
        # 隐藏敏感信息，只显示URL的host部分
        webhook_display = DINGTALK_WEBHOOK.split('/robot/send')[0] + '/robot/send?...'
        logger.info(f"正在发送消息到钉钉: {webhook_display}")
        
        response = requests.post(
            DINGTALK_WEBHOOK,
            json=ding_message,
            headers={"Content-Type": "application/json"},
            timeout=REQUEST_TIMEOUT
        )
        
        if response.status_code == 200:
            result = response.json()
            if result.get('errcode') == 0:
                logger.info("钉钉消息发送成功")
                return True
            else:
                logger.error(f"钉钉消息发送失败: {result.get('errmsg', '未知错误')}")
                return False
        else:
            logger.error(f"钉钉消息发送失败，状态码: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"发送失败: {str(e)}")
        return False

# 主函数
def main():
    logger.info("正在加载配置...")
    if not check_config():
        return
    
    logger.info("正在读取知识产权新闻数据...")
    data = read_daily_json()
    
    if not data:
        logger.error("无法读取数据")
        return
    
    logger.info("正在构建钉钉消息...")
    message = build_dingtalk_message(data)
    
    if not message:
        logger.error("无法构建消息")
        return
    
    logger.info("正在发送钉钉消息...")
    success = send_dingtalk_message(message)
    
    if success:
        logger.info("发送完成")
    else:
        logger.error("发送失败")

if __name__ == '__main__':
    try:
        main()
    finally:
        # 释放内存
        import gc
        gc.collect()
        logger.info('内存释放完成')