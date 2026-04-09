#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
立即发送知识产权新闻到钉钉群
"""

import json
import requests
import time
import logging

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('send_dingtalk.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# 钉钉机器人Webhook URL
DINGTALK_WEBHOOK = "https://oapi.dingtalk.com/robot/send?access_token=0fd00d37a5cdd82dd1c851c9517c65fcb5b1f8bdab855490d74a80e83c84a6e1"

# 读取daily.json文件
def read_daily_json():
    try:
        with open('daily.json', 'r', encoding='utf-8') as f:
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
            summary = item.get('summary', '无摘要')
            category = item.get('category', '未分类')
            
            message += f"{i}. {category} - {source}\n"
            message += f"标题：{title}\n"
            message += f"日期：{date}\n"
            message += f"摘要：{summary[:100]}...\n"
            message += f"链接：{link}\n\n"
        
        message += "更多资讯请查看完整内容"
    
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
                logger.error(f"钉钉消息发送失败: {result.get('errmsg')}")
                return False
        else:
            logger.error(f"钉钉消息发送失败，状态码: {response.status_code}")
            return False
    except Exception as e:
        logger.error(f"发送失败: {str(e)}")
        return False

# 主函数
def main():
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
