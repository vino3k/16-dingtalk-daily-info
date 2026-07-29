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

# 加载环境变量
def load_env():
    """加载 .env 文件中的环境变量"""
    env_file = '.env'
    if os.path.exists(env_file):
        with open(env_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                # 跳过注释和空行
                if line and not line.startswith('#') and '=' in line:
                    key, value = line.split('=', 1)
                    # 移除引号
                    value = value.strip().strip('"').strip("'")
                    os.environ.setdefault(key.strip(), value)

# 加载环境变量
load_env()

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/send_dingtalk.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 从环境变量获取钉钉机器人Webhook URL
# 优先级：环境变量 > .env 文件 > 默认值
DINGTALK_WEBHOOK = os.environ.get(
    'DINGTALK_WEBHOOK', 
    'https://oapi.dingtalk.com/robot/send?access_token=CHANGE_ME'
)

def check_config():
    """检查配置是否完整"""
    if 'CHANGE_ME' in DINGTALK_WEBHOOK:
        logger.error("钉钉 Webhook 未配置！")
        logger.error("请在 .env 文件中设置 DINGTALK_WEBHOOK 环境变量")
        logger.error("或使用环境变量: export DINGTALK_WEBHOOK='your_webhook_url'")
        return False
    return True

# 读取data/daily.json文件
def read_daily_json():
    try:
        with open('data/daily.json', 'r', encoding='utf-8') as f:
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
            timeout=10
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