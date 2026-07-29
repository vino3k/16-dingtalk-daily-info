#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PDF识别客户端
用于调用远程Linux服务器上的PaddleOCR服务处理PDF文件
直接执行即可使用
"""

import os
import sys
import base64
import shutil
import requests
from typing import Optional, Dict, Any

# 导入配置模块
from config_loader import init_config, get_ocr_config, get_network_config

# 初始化配置
init_config()

class PaddleOCRClient:
    """
    PaddleOCR客户端类
    用于与远程PaddleOCR服务进行交互
    """
    
    def __init__(self, server_url: str = None):
        """
        初始化客户端
        
        Args:
            server_url: 服务器地址，默认从配置文件读取
        """
        # 从配置文件获取默认值
        if server_url is None:
            ocr_config = get_ocr_config()
            server_url = ocr_config.get('server_url', 'http://127.0.0.1:8000')
        
        self.server_url = server_url.rstrip('/')
        self.session = requests.Session()
        
        # 从配置文件获取超时设置
        ocr_config = get_ocr_config()
        self.timeout = ocr_config.get('timeout', 300)
    
    def health_check(self) -> Dict[str, Any]:
        """
        健康检查
        
        Returns:
            服务器健康状态
        """
        # 使用正确的健康检查路径
        url = f"{self.server_url}/health"
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def ocr_pdf(self, pdf_path: str) -> Optional[Dict[str, Any]]:
        """
        对PDF文件进行OCR识别
        
        Args:
            pdf_path: PDF文件路径
        
        Returns:
            OCR识别结果，如果失败返回None
        """
        if not os.path.exists(pdf_path):
            print(f"错误：文件不存在: {pdf_path}")
            return None
        
        if not pdf_path.endswith('.pdf'):
            print(f"错误：文件不是PDF格式: {pdf_path}")
            return None
        
        # 使用正确的OCR接口路径
        url = f"{self.server_url}/ocr"
        
        try:
            # 读取PDF文件并转换为Base64
            print(f"读取PDF文件: {pdf_path}")
            with open(pdf_path, 'rb') as f:
                pdf_content = f.read()
            print(f"PDF文件大小: {len(pdf_content)} 字节")
            
            # 转换为Base64
            print("转换为Base64编码...")
            base64_pdf = base64.b64encode(pdf_content).decode('utf-8')
            print(f"Base64编码后长度: {len(base64_pdf)} 字符")
            
            # 构建请求数据
            data = {
                "file": base64_pdf,
                "fileType": 0,  # 0表示PDF文件
                "useDocOrientationClassify": False,
                "useDocUnwarping": False,
                "useTextlineOrientation": False
            }
            
            # 发送请求
            print(f"发送请求到: {url}")
            response = self.session.post(
                url, 
                json=data, 
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            
            # 检查响应状态
            print(f"响应状态码: {response.status_code}")
            response.raise_for_status()
            
            # 解析响应
            print("解析响应...")
            result = response.json()
            print(f"响应结果: {result}")
            
            # 检查响应中的错误码
            if result.get('errorCode') == 0:
                print("OCR识别成功！")
                return result
            else:
                print(f"OCR识别失败: {result.get('errorMsg', '未知错误')}")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"请求失败: {str(e)}")
            return None
        except Exception as e:
            print(f"处理失败: {str(e)}")
            import traceback
            traceback.print_exc()  # 打印详细的错误堆栈
            return None
    
    def ocr_image(self, image_path: str) -> Optional[Dict[str, Any]]:
        """
        对图片文件进行OCR识别
        
        Args:
            image_path: 图片文件路径
        
        Returns:
            OCR识别结果，如果失败返回None
        """
        if not os.path.exists(image_path):
            print(f"错误：文件不存在: {image_path}")
            return None
        
        allowed_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
        if not any(image_path.lower().endswith(ext) for ext in allowed_extensions):
            print(f"错误：文件不是支持的图片格式: {image_path}")
            return None
        
        # 使用正确的OCR接口路径
        url = f"{self.server_url}/ocr"
        
        try:
            # 读取图片文件并转换为Base64
            with open(image_path, 'rb') as f:
                image_content = f.read()
            base64_image = base64.b64encode(image_content).decode('utf-8')
            
            # 构建请求数据
            data = {
                "file": base64_image,
                "fileType": 1,  # 1表示图像文件
                "useDocOrientationClassify": False,
                "useDocUnwarping": False,
                "useTextlineOrientation": False
            }
            
            # 发送请求
            response = self.session.post(
                url, 
                json=data, 
                timeout=self.timeout,
                headers={"Content-Type": "application/json"}
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            print(f"请求失败: {str(e)}")
            return None
        except Exception as e:
            print(f"处理失败: {str(e)}")
            return None
    
    def save_ocr_result(self, result: Dict[str, Any], output_path: str) -> bool:
        """
        保存OCR结果到文件
        
        Args:
            result: OCR识别结果
            output_path: 输出文件路径
        
        Returns:
            是否保存成功
        """
        try:
            if result.get('errorCode') == 0:
                # 从新的响应格式中提取文本
                ocr_results = result.get('result', {}).get('ocrResults', [])
                full_text = "\n".join([item.get('prunedResult', {}).get('text', '') for item in ocr_results])
                
                # 确保输出目录存在
                output_dir = os.path.dirname(output_path)
                if output_dir and not os.path.exists(output_dir):
                    os.makedirs(output_dir, exist_ok=True)
                
                # 保存文本结果
                with open(output_path, 'w', encoding='utf-8') as f:
                    f.write(full_text)
                
                print(f"OCR结果已保存到: {output_path}")
                return True
            else:
                print(f"保存失败：{result.get('errorMsg', '未知错误')}")
                return False
        except Exception as e:
            print(f"保存失败: {str(e)}")
            return False

class PDFProcessor:
    """
    PDF文件处理器类
    处理PDF文件的OCR识别和后续操作
    """
    
    def __init__(self, 
                 new_data_dir: str = "00_new_data",
                 old_data_dir: str = "01_old_data",
                 output_dir: str = "02_pdf_to_txt",
                 server_url: str = None):
        """
        初始化PDF处理器
        
        Args:
            new_data_dir: 新PDF文件目录
            old_data_dir: 处理完成的PDF文件目录
            output_dir: OCR结果输出目录
            server_url: PaddleOCR服务器地址，默认从配置文件读取
        """
        self.new_data_dir = new_data_dir
        self.old_data_dir = old_data_dir
        self.output_dir = output_dir
        self.client = PaddleOCRClient(server_url=server_url)
        
        # 确保目录存在
        self._ensure_directories()
    
    def _ensure_directories(self):
        """
        确保必要的目录存在
        """
        for directory in [self.new_data_dir, self.old_data_dir, self.output_dir]:
            if not os.path.exists(directory):
                os.makedirs(directory, exist_ok=True)
                print(f"创建目录: {directory}")
    
    def get_pdf_files(self) -> list:
        """
        获取新数据目录中的PDF文件列表
        
        Returns:
            PDF文件路径列表
        """
        pdf_files = []
        
        # 打印当前工作目录和实际路径
        print(f"当前工作目录: {os.getcwd()}")
        print(f"新数据目录路径: {self.new_data_dir}")
        print(f"新数据目录绝对路径: {os.path.abspath(self.new_data_dir)}")
        
        if not os.path.exists(self.new_data_dir):
            print(f"警告：新数据目录不存在: {self.new_data_dir}")
            return pdf_files
        
        print(f"目录存在，列出所有文件:")
        try:
            all_files = os.listdir(self.new_data_dir)
            print(f"目录中的文件: {all_files}")
            
            for file_name in all_files:
                file_path = os.path.join(self.new_data_dir, file_name)
                print(f"检查文件: {file_name}, 是文件: {os.path.isfile(file_path)}, 是PDF: {file_name.endswith('.pdf')}")
                if os.path.isfile(file_path) and file_name.endswith('.pdf'):
                    pdf_files.append(file_path)
        except Exception as e:
            print(f"读取目录时出错: {str(e)}")
        
        print(f"找到的PDF文件: {pdf_files}")
        return pdf_files
    
    def process_pdf(self, pdf_path: str) -> bool:
        """
        处理单个PDF文件
        
        Args:
            pdf_path: PDF文件路径
        
        Returns:
            是否处理成功
        """
        try:
            print(f"开始处理文件: {pdf_path}")
            
            # 1. 检查文件是否存在
            if not os.path.exists(pdf_path):
                print(f"错误：文件不存在: {pdf_path}")
                return False
            
            # 2. 调用OCR服务进行识别
            print("正在进行OCR识别...")
            result = self.client.ocr_pdf(pdf_path)
            
            if not result:
                print("OCR识别失败: 无响应")
                return False
            
            if result.get('errorCode') != 0:
                print(f"OCR识别失败: {result.get('errorMsg', '未知错误')}")
                return False
            
            print("OCR识别成功！")
            
            # 3. 生成输出文件名
            file_name = os.path.basename(pdf_path)
            output_file_name = os.path.splitext(file_name)[0] + '.txt'
            output_path = os.path.join(self.output_dir, output_file_name)
            
            # 4. 保存OCR结果
            print(f"正在保存结果到: {output_path}")
            if not self.client.save_ocr_result(result, output_path):
                print("保存结果失败")
                return False
            
            # 5. 移动处理完成的PDF文件到旧数据目录
            dest_path = os.path.join(self.old_data_dir, file_name)
            print(f"正在移动文件到: {dest_path}")
            
            # 处理目标文件已存在的情况
            if os.path.exists(dest_path):
                # 添加时间戳或序号避免覆盖
                base_name, ext = os.path.splitext(file_name)
                counter = 1
                while os.path.exists(os.path.join(self.old_data_dir, f"{base_name}_{counter}{ext}")):
                    counter += 1
                dest_path = os.path.join(self.old_data_dir, f"{base_name}_{counter}{ext}")
                print(f"目标文件已存在，使用新文件名: {os.path.basename(dest_path)}")
            
            shutil.move(pdf_path, dest_path)
            print(f"文件移动成功: {dest_path}")
            
            print(f"文件处理完成: {file_name}")
            return True
            
        except Exception as e:
            print(f"处理文件时出错: {str(e)}")
            return False
    
    def process_all_pdfs(self) -> tuple:
        """
        处理所有新数据目录中的PDF文件
        
        Returns:
            (成功处理的文件数, 总文件数)
        """
        pdf_files = self.get_pdf_files()
        total_files = len(pdf_files)
        success_count = 0
        
        if total_files == 0:
            print("没有发现PDF文件需要处理")
            return (0, 0)
        
        print(f"发现 {total_files} 个PDF文件需要处理")
        
        for pdf_file in pdf_files:
            if self.process_pdf(pdf_file):
                success_count += 1
            print("-" * 50)
        
        print(f"处理完成：成功 {success_count} 个，失败 {total_files - success_count} 个，总计 {total_files} 个")
        return (success_count, total_files)
    
    def check_server_health(self) -> bool:
        """
        检查服务器健康状态
        
        Returns:
            服务器是否健康
        """
        print("正在检查服务器健康状态...")
        health_status = self.client.health_check()
        
        if health_status.get('status') == 'healthy':
            print("服务器状态正常")
            return True
        else:
            print(f"服务器状态异常: {health_status.get('message', '未知错误')}")
            return False

def main():
    """
    主函数
    """
    print("=" * 60)
    print("PDF识别客户端")
    print("=" * 60)
    
    # 初始化PDF处理器（默认从配置文件读取server_url）
    processor = PDFProcessor(
        new_data_dir="00_new_data",
        old_data_dir="01_old_data",
        output_dir="02_pdf_to_txt"
    )
    
    # 检查服务器健康状态
    print("\n1. 检查服务器健康状态")
    print("-" * 40)
    health_ok = processor.check_server_health()
    
    if not health_ok:
        ocr_config = get_ocr_config()
        server_url = ocr_config.get('server_url', '未知')
        print("警告：服务器状态异常，继续处理可能会失败")
        print(f"错误原因：OCR服务器（{server_url}）无法连接")
        print("请检查：")
        print("1. OCR服务器是否正在运行")
        print("2. 网络连接是否正常")
        print("3. 服务器地址和端口是否正确")
        # 自动继续处理，不询问用户
        print("自动继续处理...")
    
    # 处理所有PDF文件
    print("\n2. 开始处理PDF文件")
    print("-" * 40)
    success_count, total_files = processor.process_all_pdfs()
    
    # 输出处理结果
    print("\n3. 处理结果汇总")
    print("-" * 40)
    print(f"总计发现: {total_files} 个PDF文件")
    print(f"成功处理: {success_count} 个文件")
    print(f"处理失败: {total_files - success_count} 个文件")
    
    if success_count > 0:
            print(f"\nOCR结果已保存到: 02_pdf_to_txt 目录")
            print(f"处理完成的PDF已移动到: 01_old_data 目录")
    
    print("\n" + "=" * 60)
    print("处理完成！")
    print("=" * 60)
    
    return 0 if success_count == total_files else 1

if __name__ == "__main__":
    sys.exit(main())
