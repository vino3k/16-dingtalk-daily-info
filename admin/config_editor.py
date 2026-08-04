# admin/config_editor.py
"""
config.json 读写封装
提供安全的配置读写能力：备份、验证、回滚
"""
import os
import json
import shutil
from datetime import datetime
from typing import Dict, Any, List, Optional


class ConfigEditor:
    """配置文件编辑器"""

    def __init__(self, config_path: str = None):
        """
        初始化配置编辑器

        Args:
            config_path: config.json 路径，默认使用项目根目录的 config.json
        """
        if config_path is None:
            # 默认路径：项目根目录/config.json
            self.config_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                'config.json'
            )
        else:
            self.config_path = config_path

        self.config_dir = os.path.dirname(self.config_path)

    def load(self) -> Dict[str, Any]:
        """
        加载配置文件

        Returns:
            配置字典
        """
        with open(self.config_path, 'r', encoding='utf-8') as f:
            return json.load(f)

    def save(self, data: Dict[str, Any], create_backup: bool = True) -> str:
        """
        保存配置到文件

        Args:
            data: 配置字典
            create_backup: 是否创建备份

        Returns:
            备份文件路径（如果创建了备份）

        Raises:
            ValueError: JSON 验证失败
            IOError: 文件写入失败
        """
        # 1. 验证 JSON 序列化
        try:
            json_str = json.dumps(data, ensure_ascii=False, indent=2)
        except (TypeError, ValueError) as e:
            raise ValueError(f"配置数据不是有效的 JSON: {str(e)}")

        # 2. 创建备份
        backup_path = None
        if create_backup and os.path.exists(self.config_path):
            timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
            backup_path = os.path.join(
                self.config_dir,
                f'config.json.bak.{timestamp}'
            )
            shutil.copy2(self.config_path, backup_path)

        # 3. 写入新配置（先写临时文件，再原子替换）
        temp_path = self.config_path + '.tmp'
        try:
            with open(temp_path, 'w', encoding='utf-8') as f:
                f.write(json_str)

            # 验证写入的文件
            with open(temp_path, 'r', encoding='utf-8') as f:
                json.load(f)

            # 原子替换
            os.replace(temp_path, self.config_path)
        except Exception as e:
            # 写入失败，清理临时文件
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise IOError(f"配置写入失败: {str(e)}")

        return backup_path

    def get_sites(self) -> Dict[str, Any]:
        """获取所有网站配置"""
        data = self.load()
        return data.get('sites', {})

    def get_site(self, site_key: str) -> Optional[Dict[str, Any]]:
        """获取单个网站配置"""
        sites = self.get_sites()
        return sites.get(site_key)

    def add_site(self, site_key: str, site_data: Dict[str, Any]) -> str:
        """添加网站"""
        data = self.load()
        if 'sites' not in data:
            data['sites'] = {}
        if site_key in data['sites']:
            raise ValueError(f"网站 {site_key} 已存在")
        data['sites'][site_key] = site_data
        return self.save(data)

    def update_site(self, site_key: str, site_data: Dict[str, Any]) -> str:
        """更新网站"""
        data = self.load()
        if 'sites' not in data or site_key not in data['sites']:
            raise ValueError(f"网站 {site_key} 不存在")
        data['sites'][site_key] = site_data
        return self.save(data)

    def delete_site(self, site_key: str) -> str:
        """删除网站"""
        data = self.load()
        if 'sites' not in data or site_key not in data['sites']:
            raise ValueError(f"网站 {site_key} 不存在")
        del data['sites'][site_key]
        return self.save(data)

    def get_time_range_hours(self) -> int:
        """获取时间范围（小时）"""
        data = self.load()
        return data.get('spider', {}).get('time_range_hours', 24)

    def set_time_range_hours(self, hours: int) -> str:
        """设置时间范围"""
        if hours < 1 or hours > 168:
            raise ValueError("时间范围必须在 1-168 小时之间")
        data = self.load()
        if 'spider' not in data:
            data['spider'] = {}
        data['spider']['time_range_hours'] = hours
        return self.save(data)

    def get_allowed_domains(self) -> List[str]:
        """获取域名白名单（兼容 spider.allowed_domains 和根级 allowed_domains）"""
        data = self.load()
        # 优先读取 spider.allowed_domains（实际位置）
        spider = data.get('spider', {})
        if 'allowed_domains' in spider:
            return spider['allowed_domains']
        # 兼容根级别
        return data.get('allowed_domains', [])

    def set_allowed_domains(self, domains: List[str]) -> str:
        """设置域名白名单（写入 spider.allowed_domains，保持与原文件结构一致）"""
        data = self.load()
        if 'spider' not in data:
            data['spider'] = {}
        data['spider']['allowed_domains'] = domains
        return self.save(data)

    def get_schedule(self) -> Dict[str, Any]:
        """获取定时执行配置

        Returns:
            dict: 包含 execution_hour、execution_minute、check_interval_seconds、cleanup_interval_hours
        """
        data = self.load()
        schedule = data.get('schedule', {})
        return {
            'execution_hour': schedule.get('execution_hour', 10),
            'execution_minute': schedule.get('execution_minute', 0),
            'check_interval_seconds': schedule.get('check_interval_seconds', 600),
            'cleanup_interval_hours': schedule.get('cleanup_interval_hours', 6)
        }

    def set_schedule(self, hour: int, minute: int) -> str:
        """设置定时执行时间（小时+分钟）

        Args:
            hour: 0-23 之间的整数
            minute: 0-59 之间的整数

        Returns:
            备份文件路径
        """
        if not isinstance(hour, int) or hour < 0 or hour > 23:
            raise ValueError("hour 必须是 0-23 之间的整数")
        if not isinstance(minute, int) or minute < 0 or minute > 59:
            raise ValueError("minute 必须是 0-59 之间的整数")

        data = self.load()
        if 'schedule' not in data:
            data['schedule'] = {}
        data['schedule']['execution_hour'] = hour
        data['schedule']['execution_minute'] = minute
        return self.save(data)
