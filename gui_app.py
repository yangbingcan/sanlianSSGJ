#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
三联实施工具 - 统一版本
整合了所有功能，提供完整的GUI界面
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import tempfile
import shutil
import zipfile
import xml.etree.ElementTree as ET
import re
import csv
from PIL import Image, ImageDraw, ImageFont
from concurrent.futures import ThreadPoolExecutor, as_completed
import multiprocessing

# 设置中文字体支持
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

class ExcelImageExtractor:
    """Excel图片提取核心类"""
    
    def __init__(self):
        self._is_cancelled = False
    
    def cancel(self):
        """取消当前操作"""
        self._is_cancelled = True
    
    def is_cancelled(self):
        """检查是否已取消"""
        return self._is_cancelled
    
    def apply_watermark(self, img_path, watermark_config):
        """
        应用水印到图片
        
        Args:
            img_path (str): 图片路径
            watermark_config (dict): 水印配置
            
        Returns:
            str: 处理后的图片路径
        """
        try:
            # 打开图片
            img = Image.open(img_path)
            
            # 确保图片是RGB或RGBA模式
            if img.mode not in ['RGB', 'RGBA']:
                img = img.convert('RGB')
            
            watermark_type = watermark_config.get('type', '固定文本')
            
            if watermark_type == '固定图片':
                # 应用图片水印
                image_path = watermark_config.get('image_path', '')
                if image_path and os.path.exists(image_path):
                    # 打开水印图片
                    watermark_img = Image.open(image_path)
                    watermark_img = watermark_img.convert('RGBA')
                    
                    # 计算水印位置
                    img_width, img_height = img.size
                    watermark_width, watermark_height = watermark_img.size
                    margin = 20
                    position = watermark_config.get('position', '右下')
                    
                    # 获取用户设置的缩放比例（百分比）
                    scale_percent = watermark_config.get('scale', 25)
                    # 转换为小数比例
                    scale = scale_percent / 100.0
                    
                    # 根据缩放比例计算新的水印尺寸
                    new_width = int(watermark_width * scale)
                    new_height = int(watermark_height * scale)
                    
                    # 确保水印至少有1x1像素
                    new_width = max(1, new_width)
                    new_height = max(1, new_height)
                    
                    # 缩放水印图片
                    watermark_img = watermark_img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    # 更新水印尺寸
                    watermark_width, watermark_height = new_width, new_height
                    
                    # 获取透明度设置（百分比）
                    opacity = watermark_config.get('opacity', 100)
                    # 转换为0-1范围
                    opacity = opacity / 100.0
                    
                    # 调整水印透明度
                    if opacity < 1.0:
                        # 创建一个新的水印图片，调整透明度
                        alpha = watermark_img.split()[3]
                        alpha = alpha.point(lambda p: p * opacity)
                        watermark_img.putalpha(alpha)
                    
                    # 根据选择的位置计算水印坐标
                    if position == '左上':
                        x = margin
                        y = margin
                    elif position == '右上':
                        x = img_width - watermark_width - margin
                        y = margin
                    elif position == '左下':
                        x = margin
                        y = img_height - watermark_height - margin
                    else:  # 右下
                        x = img_width - watermark_width - margin
                        y = img_height - watermark_height - margin
                    
                    # 合成水印
                    img.paste(watermark_img, (x, y), watermark_img)
            else:
                # 应用文本水印
                # 创建绘图对象
                draw = ImageDraw.Draw(img)
                
                # 设置水印文本和样式
                watermark_type = watermark_config.get('type', '固定文本')
                text = watermark_config.get('text', '三联实施工具')
                
                # 根据水印类型生成文本
                if watermark_type == '日期':
                    # 生成日期水印
                    from datetime import datetime
                    date_format = watermark_config.get('date_format', 'YYYY-MM-DD')
                    now = datetime.now()
                    
                    # 根据格式返回日期字符串
                    if date_format == 'YYYY-MM-DD':
                        text = now.strftime('%Y-%m-%d')
                    elif date_format == 'YYYY/MM/DD':
                        text = now.strftime('%Y/%m/%d')
                    elif date_format == 'MM-DD-YYYY':
                        text = now.strftime('%m-%d-%Y')
                    elif date_format == 'DD/MM/YYYY':
                        text = now.strftime('%d/%m/%Y')
                    elif date_format == 'YYYY-MM-DD HH:MM:SS':
                        text = now.strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        text = now.strftime('%Y-%m-%d')
                elif watermark_type == '图片名称':
                    # 使用图片名称作为水印文本
                    # text已经在调用前设置好了
                    pass
                
                font_size = watermark_config.get('font_size', 20)
                text_color = watermark_config.get('text_color', '#808080')
                
                # 获取透明度设置（百分比）
                opacity = watermark_config.get('opacity', 100)
                # 转换为0-255范围
                opacity_value = int(opacity * 2.55)
                
                # 处理文本颜色，添加透明度
                from PIL import ImageColor
                rgb_color = ImageColor.getrgb(text_color)
                # 创建RGBA颜色，添加透明度
                rgba_color = rgb_color + (opacity_value,)
                
                # 使用默认字体
                font = ImageFont.load_default()
                
                # 首先尝试使用用户选择的字体
                user_font = watermark_config.get('font_family', 'simhei.ttf')
                try:
                    font = ImageFont.truetype(user_font, font_size)
                except:
                    # 如果用户选择的字体不可用，尝试使用系统中支持中文的字体
                    chinese_fonts = ['simhei.ttf', 'simsun.ttc', 'msyh.ttc', 'msyhbd.ttc', 'arial.ttf']
                    for font_name in chinese_fonts:
                        try:
                            font = ImageFont.truetype(font_name, font_size)
                            break
                        except:
                            continue
                
                # 计算文本大小和位置
                text_bbox = draw.textbbox((0, 0), text, font=font)
                text_width = text_bbox[2] - text_bbox[0]
                text_height = text_bbox[3] - text_bbox[1]
                
                # 计算水印位置
                img_width, img_height = img.size
                margin = 20
                position = watermark_config.get('position', '右下')
                
                # 根据选择的位置计算水印坐标
                if position == '左上':
                    x = margin
                    y = margin
                elif position == '右上':
                    x = img_width - text_width - margin
                    y = margin
                elif position == '左下':
                    x = margin
                    y = img_height - text_height - margin
                else:  # 右下
                    x = img_width - text_width - margin
                    y = img_height - text_height - margin
                
                # 绘制文本水印
                draw.text((x, y), text, font=font, fill=rgba_color)
            
            # 保存处理后的图片
            img.save(img_path)
            
            return img_path
        except Exception as e:
            # 如果水印处理失败，返回原始图片
            from datetime import datetime
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
            print(f"[{timestamp}] [DEBUG] [ExcelImageExtractor] 水印处理失败: {str(e)}")
            return img_path
    
    def generate_image_watermark(self, watermark_config):
        """
        生成图片水印
        
        Args:
            watermark_config (dict): 水印配置
            
        Returns:
            Image: 水印图片
        """
        image_path = watermark_config.get('image_path', '')
        if not image_path or not os.path.exists(image_path):
            return None
        
        try:
            watermark = Image.open(image_path)
            return watermark.convert('RGBA')
        except Exception as e:
            return None
    
    def generate_text_watermark(self, img, watermark_config):
        """
        生成文本水印
        
        Args:
            img (Image): 原始图片
            watermark_config (dict): 水印配置
            
        Returns:
            Image: 水印图片
        """
        # 优先使用watermark_config中已经存在的text字段
        text = watermark_config.get('text', '')
        
        # 如果没有text字段，根据水印类型生成
        if not text:
            watermark_type = watermark_config.get('type', '固定文本')
            
            if watermark_type == '固定文本':
                # 对于固定文本水印，如果没有设置文本，使用默认文本
                text = "三联实施工具"
            elif watermark_type == '日期':
                # 对于日期水印，生成当前日期
                text = self.get_current_date(watermark_config.get('date_format', 'YYYY-MM-DD'))
            elif watermark_type == '图片名称':
                # 图片名称水印应该在调用时已经设置了text字段
                # 如果没有设置，返回None
                return None
        
        if not text:
            return None
        
        # 获取文本颜色和字体大小
        text_color = watermark_config.get('text_color', '#808080')
        font_size = watermark_config.get('font_size', 20)
        
        # 创建文本水印
        try:
            # 创建一个透明的水印图片
            watermark = Image.new('RGBA', img.size, (0, 0, 0, 0))
            draw = ImageDraw.Draw(watermark)
            
            # 使用默认字体
            font = ImageFont.load_default()
            # 尝试使用系统字体
            try:
                from PIL import ImageFont
                font = ImageFont.truetype('arial.ttf', font_size)
            except:
                pass
            
            # 计算文本大小
            text_bbox = draw.textbbox((0, 0), text, font=font)
            text_width = text_bbox[2] - text_bbox[0]
            text_height = text_bbox[3] - text_bbox[1]
            
            # 创建合适大小的水印图片
            watermark = Image.new('RGBA', (text_width, text_height), (0, 0, 0, 0))
            draw = ImageDraw.Draw(watermark)
            
            # 确保文本颜色包含透明度信息
            if isinstance(text_color, str):
                # 如果是字符串颜色值，转换为RGBA元组，添加透明度
                from PIL import ImageColor
                rgb_color = ImageColor.getrgb(text_color)
                # 添加透明度（默认50%不透明度）
                rgba_color = rgb_color + (128,)
            else:
                # 如果已经是元组，确保包含透明度
                rgba_color = text_color if len(text_color) == 4 else text_color + (128,)
            
            # 绘制文本
            draw.text((0, 0), text, font=font, fill=rgba_color)
            
            return watermark
        except Exception as e:
            return None
    
    def calculate_watermark_position(self, img, watermark, position):
        """
        计算水印位置
        
        Args:
            img (Image): 原始图片
            watermark (Image): 水印图片
            position (str): 水印位置（左上、左下、右上、右下）
            
        Returns:
            tuple: 水印位置坐标 (x, y)
        """
        img_width, img_height = img.size
        watermark_width, watermark_height = watermark.size
        
        # 默认边距为图片宽度和高度的5%
        margin_x = int(img_width * 0.05)
        margin_y = int(img_height * 0.05)
        
        # 计算水印位置
        if position == '左上':
            return (margin_x, margin_y)
        elif position == '右上':
            return (img_width - watermark_width - margin_x, margin_y)
        elif position == '左下':
            return (margin_x, img_height - watermark_height - margin_y)
        elif position == '右下':
            return (img_width - watermark_width - margin_x, img_height - watermark_height - margin_y)
        else:
            # 默认右下
            return (img_width - watermark_width - margin_x, img_height - watermark_height - margin_y)
    
    def get_current_date(self, date_format):
        """
        获取当前日期
        
        Args:
            date_format (str): 日期格式
            
        Returns:
            str: 当前日期字符串
        """
        from datetime import datetime
        now = datetime.now()
        
        # 根据格式返回日期字符串
        if date_format == 'YYYY-MM-DD':
            return now.strftime('%Y-%m-%d')
        elif date_format == 'YYYY/MM/DD':
            return now.strftime('%Y/%m/%d')
        elif date_format == 'MM-DD-YYYY':
            return now.strftime('%m-%d-%Y')
        elif date_format == 'DD/MM/YYYY':
            return now.strftime('%d/%m/%Y')
        elif date_format == 'YYYY-MM-DD HH:MM:SS':
            return now.strftime('%Y-%m-%d %H:%M:%S')
        else:
            return now.strftime('%Y-%m-%d')
    
    def parse_drawing_xml(self, drawing_xml_path):
        """
        解析drawing1.xml文件，提取每个图片的行列位置、大小和对应的rId
        
        Args:
            drawing_xml_path (str): drawing1.xml文件路径
            
        Returns:
            list: 包含图片信息的列表，每个元素为dict，包含row, col, rId, width, height, from_col_off, from_row_off, to_col, to_row, to_col_off, to_row_off
        """
        namespaces = {
            'xdr': 'http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing',
            'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
            'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
        }
        
        tree = ET.parse(drawing_xml_path)
        root = tree.getroot()
        
        image_info_list = []
        
        for two_cell_anchor in root.findall('xdr:twoCellAnchor', namespaces):
            if self.is_cancelled():
                return []
            
            # 获取起始位置（from元素）
            from_elem = two_cell_anchor.find('xdr:from', namespaces)
            if from_elem is None:
                continue
            
            # 提取起始行列信息
            col_elem = from_elem.find('xdr:col', namespaces)
            row_elem = from_elem.find('xdr:row', namespaces)
            col_off_elem = from_elem.find('xdr:colOff', namespaces)
            row_off_elem = from_elem.find('xdr:rowOff', namespaces)
            
            if col_elem is None or row_elem is None:
                continue
            
            col = int(col_elem.text)
            row = int(row_elem.text)
            # 提取偏移量（精确位置）
            col_off = int(col_off_elem.text) if col_off_elem is not None else 0
            row_off = int(row_off_elem.text) if row_off_elem is not None else 0
            
            # 获取结束位置（to元素），用于计算图片大小
            to_elem = two_cell_anchor.find('xdr:to', namespaces)
            if to_elem is None:
                continue
            
            to_col_elem = to_elem.find('xdr:col', namespaces)
            to_row_elem = to_elem.find('xdr:row', namespaces)
            to_col_off_elem = to_elem.find('xdr:colOff', namespaces)
            to_row_off_elem = to_elem.find('xdr:rowOff', namespaces)
            
            if to_col_elem is None or to_row_elem is None:
                continue
            
            to_col = int(to_col_elem.text)
            to_row = int(to_row_elem.text)
            to_col_off = int(to_col_off_elem.text) if to_col_off_elem is not None else 0
            to_row_off = int(to_row_off_elem.text) if to_row_off_elem is not None else 0
            
            # 计算图片大小（列数和行数）
            width_cols = to_col - col
            height_rows = to_row - row
            
            # 获取图片元素
            pic_elem = two_cell_anchor.find('xdr:pic', namespaces)
            if pic_elem is None:
                continue
            
            # 获取blipFill元素
            blip_fill_elem = pic_elem.find('xdr:blipFill', namespaces)
            if blip_fill_elem is None:
                continue
            
            # 获取blip元素，其中包含rId
            blip_elem = blip_fill_elem.find('a:blip', namespaces)
            if blip_elem is None:
                continue
            
            # 获取rId
            rid = blip_elem.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed')
            if rid is None:
                continue
            
            # 获取图片大小信息（从spPr元素）
            sp_pr_elem = pic_elem.find('xdr:spPr', namespaces)
            xfrm_elem = sp_pr_elem.find('a:xfrm', namespaces) if sp_pr_elem is not None else None
            ext_elem = sp_pr_elem.find('a:ext', namespaces) if sp_pr_elem is not None else None
            
            # 初始化大小信息
            width = 0
            height = 0
            
            # 尝试从xfrm元素获取大小
            if xfrm_elem is not None:
                ext_elem = xfrm_elem.find('a:ext', namespaces)
                if ext_elem is not None:
                    cx_elem = ext_elem.find('a:cx', namespaces)
                    cy_elem = ext_elem.find('a:cy', namespaces)
                    if cx_elem is not None and cy_elem is not None:
                        width = int(cx_elem.text)
                        height = int(cy_elem.text)
            
            # 如果没有获取到大小，尝试从pic:spPr/a:xfrm/a:ext获取
            if width == 0 or height == 0:
                ext_elem = sp_pr_elem.find('a:ext', namespaces) if sp_pr_elem is not None else None
                if ext_elem is not None:
                    cx_elem = ext_elem.find('a:cx', namespaces)
                    cy_elem = ext_elem.find('a:cy', namespaces)
                    if cx_elem is not None and cy_elem is not None:
                        width = int(cx_elem.text)
                        height = int(cy_elem.text)
            
            # 添加到图片信息列表
            image_info_list.append({
                'row': row,
                'col': col,
                'row_off': row_off,
                'col_off': col_off,
                'to_row': to_row,
                'to_col': to_col,
                'to_row_off': to_row_off,
                'to_col_off': to_col_off,
                'width_cols': width_cols,
                'height_rows': height_rows,
                'width': width,
                'height': height,
                'rId': rid
            })
        
        return image_info_list
    
    def parse_rels_xml(self, rels_xml_path):
        """
        解析drawing1.xml.rels文件，建立rId到实际图片文件的映射
        
        Args:
            rels_xml_path (str): drawing1.xml.rels文件路径
            
        Returns:
            dict: rId到实际图片文件的映射
        """
        namespaces = {
            'rel': 'http://schemas.openxmlformats.org/package/2006/relationships'
        }
        
        tree = ET.parse(rels_xml_path)
        root = tree.getroot()
        
        rid_to_image = {}
        
        for rel in root.findall('rel:Relationship', namespaces):
            if self.is_cancelled():
                return {}
            
            rid = rel.get('Id')
            target = rel.get('Target')
            
            if rid and target:
                image_filename = os.path.basename(target)
                rid_to_image[rid] = image_filename
        
        return rid_to_image
    
    def _process_single_image(self, idx, product_row, img_idx, img_data, media_dir, header, output_dir, category_col_index, output_format, naming_rule, watermark_config):
        """处理单张图片的内部方法
        
        Args:
            idx (int): 商品行索引
            product_row (dict): 商品行数据
            img_idx (int): 图片索引
            img_data (dict): 图片数据
            media_dir (str): 媒体文件目录
            header (list): 表头列表
            output_dir (str): 输出目录
            category_col_index (int): 分类列索引
            output_format (str): 输出格式
            naming_rule (str): 命名规则
            watermark_config (dict): 水印配置
            
        Returns:
            dict: 映射关系数据，处理失败返回None
        """
        try:
            row_num = product_row['row_num']
            row_data = product_row['data']
            
            # 使用第一列作为商品标识
            product_id = row_data[0] if row_data and row_data[0] else f"row_{row_num}"
            
            # 获取图片信息和文件名
            image_info = img_data['image_info']
            img_filename = img_data['filename']
            img_path = os.path.join(media_dir, img_filename)
            
            # 生成新的图片文件名和扩展名
            img_ext = os.path.splitext(img_filename)[1]
            original_ext = img_ext[1:].lower()  # 移除点号，转为小写
            
            # 确定输出格式和扩展名
            if output_format != "保持原格式":
                target_ext = output_format.lower()
                target_format = output_format
            else:
                target_ext = original_ext
                target_format = output_format
            
            # 替换命名规则中的变量
            base_filename = naming_rule
            base_filename = base_filename.replace("{商品标识}", str(product_id))
            base_filename = base_filename.replace("{行号}", str(row_num))
            base_filename = base_filename.replace("{序号}", str(img_idx+1))
            base_filename = base_filename.replace("{扩展名}", target_ext)  # 使用目标扩展名
            
            # 替换所有Excel列变量
            for i, header_name in enumerate(header):
                if i < len(row_data):
                    cell_value = str(row_data[i]) if row_data[i] is not None else ""
                    base_filename = base_filename.replace(f"{{{header_name}}}", cell_value)
            
            # 生成最终文件名 - 确保使用正确的目标扩展名
            target_ext_with_dot = f".{target_ext}"
            if base_filename.lower().endswith(target_ext_with_dot):
                # 如果已经包含正确的扩展名，直接使用
                new_img_filename = base_filename
            else:
                # 移除可能存在的其他扩展名，添加正确的目标扩展名
                base_name_without_ext = os.path.splitext(base_filename)[0]
                new_img_filename = f"{base_name_without_ext}{target_ext_with_dot}"
            
            # 根据分类创建子目录
            final_output_dir = output_dir
            if category_col_index is not None:
                if category_col_index < len(row_data):
                    category_value = row_data[category_col_index]
                    if category_value is not None:
                        # 创建分类子目录
                        category_dir = str(category_value).strip()
                        final_output_dir = os.path.join(output_dir, category_dir)
                        if not os.path.exists(final_output_dir):
                            os.makedirs(final_output_dir)
            
            new_img_path = os.path.join(final_output_dir, new_img_filename)
            
            # 处理图片
            if output_format != "保持原格式":
                # 进行格式转换
                try:
                    with Image.open(img_path) as img:
                        # 对于JPG格式，需要处理透明度
                        if target_format == "JPG" and img.mode in ("RGBA", "LA"):
                            background = Image.new("RGB", img.size, (255, 255, 255))
                            background.paste(img, mask=img.split()[3] if img.mode == "RGBA" else img.split()[1])
                            background.save(new_img_path, target_format)
                        else:
                            img.save(new_img_path, target_format)
                except Exception as e:
                    # 如果转换失败，尝试直接复制
                    shutil.copy2(img_path, new_img_path)
            else:
                # 保持原格式，直接复制
                shutil.copy2(img_path, new_img_path)
            
            # 应用水印
            if watermark_config and watermark_config.get('enabled', False):
                # 对于图片名称水印，需要更新水印配置
                if watermark_config.get('type') == '图片名称':
                    # 使用图片名称作为水印文本
                    watermark_config_copy = watermark_config.copy()
                    watermark_config_copy['text'] = os.path.splitext(new_img_filename)[0]
                    # 直接调用自身的apply_watermark方法
                    self.apply_watermark(new_img_path, watermark_config_copy)
                else:
                    # 其他类型水印直接应用
                    # 直接调用自身的apply_watermark方法
                    self.apply_watermark(new_img_path, watermark_config)
            
            # 构建映射关系数据
            mapping_entry = {
                '序号': idx + 1,
                '行号': row_num,
                '商品标识': product_id,
                '原始图片文件名': img_filename,
                '原始格式': original_ext,
                '新图片文件名': new_img_filename,
                '目标格式': target_ext,
                '图片来源': f"media/{img_filename}",
                '图片位置': f"第{img_idx+1}张图片",
                '图片宽度(像素)': image_info['width'],
                '图片高度(像素)': image_info['height'],
                '起始列': image_info['col'],
                '起始行': image_info['row'],
                '起始列偏移': image_info['col_off'],
                '起始行偏移': image_info['row_off'],
                '结束列': image_info['to_col'],
                '结束行': image_info['to_row'],
                '结束列偏移': image_info['to_col_off'],
                '结束行偏移': image_info['to_row_off'],
                '宽度(列数)': image_info['width_cols'],
                '高度(行数)': image_info['height_rows']
            }
            
            # 添加商品数据列
            for i, header_name in enumerate(header):
                if i < len(row_data):
                    mapping_entry[header_name] = row_data[i]
                else:
                    mapping_entry[header_name] = ''
            
            return mapping_entry
        except Exception as e:
            return None
    
    def extract_images(self, excel_path, output_dir, mapping_file="image_mapping.csv", naming_rule="{商品标识}_row{行号}_{序号}", category_column=None, category_values=None, output_format="保持原格式", watermark_config=None, log_callback=None, progress_callback=None):
        """
        从Excel文件中提取图片，并按商品行分配图片
        
        Args:
            excel_path (str): Excel文件路径
            output_dir (str): 图片输出目录
            mapping_file (str): 映射关系输出CSV文件
            naming_rule (str): 图片命名规则，支持变量：{商品标识}, {行号}, {序号}, {扩展名}
            category_column (str, optional): 分类列名，用于根据特定列进行分类提取
            category_values (list, optional): 分类值列表，用于根据特定值进行分类提取
            output_format (str, optional): 输出图片格式，支持：保持原格式, JPG, PNG, BMP, GIF
            watermark_config (dict, optional): 水印配置参数
            log_callback (callable, optional): 日志回调函数，用于输出详细日志
            progress_callback (callable, optional): 进度回调函数，用于更新进度条
            
        Returns:
            tuple: (success, message, stats)
        """
        stats = {
            'total_rows': 0,
            'processed_rows': 0,
            'total_images': 0,
            'extracted_images': 0
        }
        
        # 日志记录辅助函数
        def log(message, level="INFO"):
            """日志记录辅助函数，支持分级日志
            
            Args:
                message (str): 日志消息
                level (str): 日志级别，支持DEBUG、INFO、WARNING、ERROR
            """
            if log_callback:
                log_callback(message, level)
        
        # 进度更新辅助函数
        def update_progress(progress, message=None):
            """进度更新辅助函数，确保进度条平滑更新
            
            Args:
                progress (float): 进度值，0-100
                message (str, optional): 进度消息
            """
            if progress_callback:
                progress_callback(progress)
        
        try:
            # 输出开始日志
            log("=== 开始Excel图片提取 ===", "INFO")
            log(f"Excel文件：{excel_path}", "INFO")
            log(f"输出目录：{output_dir}", "INFO")
            log(f"映射文件：{mapping_file}", "INFO")
            log(f"输出格式：{output_format}", "INFO")
            log(f"水印功能：{'启用' if watermark_config and watermark_config.get('enabled', False) else '禁用'}", "INFO")
            update_progress(0, "开始提取图片")
            
            # 检查Excel文件是否存在
            log("\n1. 检查输入输出文件...", "INFO")
            update_progress(5, "检查输入输出文件")
            if not os.path.exists(excel_path):
                log(f"错误：Excel文件 '{excel_path}' 不存在", "ERROR")
                return False, f"错误：Excel文件 '{excel_path}' 不存在", stats
            log(f"✓ Excel文件存在：{excel_path}", "DEBUG")
            
            # 检查输出目录，如果不存在则创建
            if not os.path.exists(output_dir):
                log(f"✓ 输出目录不存在，正在创建：{output_dir}", "DEBUG")
                os.makedirs(output_dir)
            log(f"✓ 输出目录已准备好：{output_dir}", "DEBUG")
            
            # 验证Excel文件格式
            excel_ext = os.path.splitext(excel_path)[1]
            if excel_ext not in ['.xlsx', '.xlsm']:
                log(f"错误：仅支持 .xlsx 和 .xlsm 格式的Excel文件，当前文件格式为 '{excel_ext}'", "ERROR")
                return False, f"错误：仅支持 .xlsx 和 .xlsm 格式的Excel文件，当前文件格式为 '{excel_ext}'", stats
            log(f"✓ Excel文件格式正确：{excel_ext}", "DEBUG")
            
            # 导入openpyxl
            log("\n2. 导入依赖库...", "INFO")
            update_progress(10, "导入依赖库")
            try:
                from openpyxl import load_workbook
                log("✓ 成功导入openpyxl库", "DEBUG")
            except ImportError:
                log("错误：缺少openpyxl库，请安装openpyxl", "ERROR")
                return False, "错误：缺少openpyxl库，请安装openpyxl", stats
            
            # 1. 读取Excel数据
            log("\n3. 读取Excel数据...", "INFO")
            update_progress(15, "读取Excel数据")
            wb = load_workbook(excel_path, data_only=True)
            log("✓ 成功打开Excel文件", "DEBUG")
            
            ws = wb.active
            log(f"✓ 正在处理工作表：{ws.title}", "DEBUG")
            
            max_row = ws.max_row
            stats['total_rows'] = max_row - 1  # 减去表头行
            log(f"✓ 工作表共有 {max_row} 行，其中数据行 {stats['total_rows']} 行", "INFO")
            
            header = [cell.value for cell in ws[1]]
            log(f"✓ 表头列：{header}", "DEBUG")
            
            # 查找分类列的索引
            category_col_index = None
            if category_column:
                if category_column in header:
                    category_col_index = header.index(category_column)
                    log(f"✓ 分类列 '{category_column}' 索引：{category_col_index}", "DEBUG")
                else:
                    log(f"错误：分类列 '{category_column}' 不存在于表头中", "ERROR")
                    return False, f"错误：分类列 '{category_column}' 不存在于表头中", stats
            
            product_rows = []
            log("✓ 开始读取数据行...", "DEBUG")
            for row in ws.iter_rows(min_row=2, max_row=max_row):
                if self.is_cancelled():
                    log("操作已取消", "WARNING")
                    return False, "操作已取消", stats
                
                row_num = row[0].row
                row_values = [cell.value for cell in row]
                
                # 根据分类条件过滤行
                should_process = True
                if category_col_index is not None:
                    if category_col_index < len(row_values):
                        cell_value = row_values[category_col_index]
                        if category_values:
                            should_process = cell_value in category_values
                
                if should_process:
                    product_rows.append({
                        'row_num': row_num,
                        'data': row_values
                    })
            log(f"✓ 过滤后的数据行：{len(product_rows)} 行", "INFO")
            update_progress(30, "Excel数据读取完成")
            
            # 2. 提取嵌入的图片文件
            temp_dir = tempfile.mkdtemp()
            log(f"✓ 创建临时目录：{temp_dir}", "DEBUG")
            
            try:
                # 将Excel文件复制为zip文件
                zip_path = os.path.join(temp_dir, "temp_excel.zip")
                shutil.copy2(excel_path, zip_path)
                log(f"✓ 复制Excel文件到临时目录：{zip_path}", "DEBUG")
                
                # 解压zip文件
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
                log(f"✓ 解压Excel文件到临时目录", "DEBUG")
                update_progress(40, "Excel文件解压完成")
                
                # 检查media目录
                media_dir = os.path.join(temp_dir, 'xl', 'media')
                if not os.path.exists(media_dir):
                    log(f"警告：未找到 media 目录 ({media_dir})，可能Excel文件中没有嵌入图片", "WARNING")
                    return False, f"警告：未找到 media 目录 ({media_dir})，可能Excel文件中没有嵌入图片", stats
                log(f"✓ 找到media目录：{media_dir}", "DEBUG")
                
                # 获取media目录中的所有图片文件
                media_files = os.listdir(media_dir)
                if not media_files:
                    log("警告：media目录中没有图片文件", "WARNING")
                    return False, "警告：media目录中没有图片文件", stats
                log(f"✓ 找到 {len(media_files)} 个图片文件", "INFO")
                
                # 3. 解析绘图XML文件，获取图片位置和映射关系
                # 解析drawing1.xml获取图片位置信息
                drawing_xml_path = os.path.join(temp_dir, 'xl', 'drawings', 'drawing1.xml')
                if os.path.exists(drawing_xml_path):
                    log(f"✓ 解析drawing1.xml文件：{drawing_xml_path}", "DEBUG")
                    image_info_list = self.parse_drawing_xml(drawing_xml_path)
                    # 按行号排序图片信息
                    image_info_list.sort(key=lambda x: x['row'])
                    log(f"✓ 解析到 {len(image_info_list)} 个图片位置信息", "INFO")
                    stats['total_images'] = len(image_info_list)
                else:
                    log("警告：未找到drawing1.xml文件，无法确定图片位置", "WARNING")
                    return False, "警告：未找到drawing1.xml文件，无法确定图片位置", stats
                
                # 解析drawing1.xml.rels获取rId到图片文件的映射
                rels_xml_path = os.path.join(temp_dir, 'xl', 'drawings', '_rels', 'drawing1.xml.rels')
                if os.path.exists(rels_xml_path):
                    log(f"✓ 解析drawing1.xml.rels文件：{rels_xml_path}", "DEBUG")
                    rid_to_image = self.parse_rels_xml(rels_xml_path)
                    log(f"✓ 建立rId到图片文件的映射关系，共 {len(rid_to_image)} 个映射", "DEBUG")
                else:
                    log("警告：未找到drawing1.xml.rels文件，无法建立图片映射关系", "WARNING")
                    return False, "警告：未找到drawing1.xml.rels文件，无法建立图片映射关系", stats
                update_progress(50, "XML文件解析完成")
                
                # 4. 为每个商品行分配图片
                # 创建行号到图片信息的映射关系
                row_to_images = {}
                for image_info in image_info_list:
                    if self.is_cancelled():
                        log("操作已取消", "WARNING")
                        return False, "操作已取消", stats
                    
                    rid = image_info['rId']
                    if rid in rid_to_image:
                        # 注意：drawing1.xml中的行号是从0开始的，而Excel实际行号是从1开始的
                        row_num = image_info['row'] + 1
                        if row_num not in row_to_images:
                            row_to_images[row_num] = []
                        # 保存完整的image_info和对应的图片文件名
                        row_to_images[row_num].append({
                            'image_info': image_info,
                            'filename': rid_to_image[rid]
                        })
                log(f"✓ 建立行号到图片的映射关系，共 {len(row_to_images)} 行有图片", "DEBUG")
                update_progress(60, "图片映射关系建立完成")
                
                # 创建映射关系列表
                mapping_data = []
                
                # 为每个商品行分配图片
                log(f"\n4. 为商品行分配图片...", "INFO")
                log(f"   共发现 {len(image_info_list)} 张图片，分布在 {len(row_to_images)} 个数据行", "INFO")
                
                # 使用线程池并行处理图片
                max_workers = min(multiprocessing.cpu_count() * 2, 16)  # 使用CPU核心数的2倍，最多16个线程
                log(f"   使用 {max_workers} 个线程并行处理图片", "INFO")
                
                # 收集所有需要处理的图片任务
                all_image_tasks = []
                for idx, product_row in enumerate(product_rows):
                    row_num = product_row['row_num']
                    if row_num in row_to_images:
                        for img_idx, img_data in enumerate(row_to_images[row_num]):
                            all_image_tasks.append((idx, product_row, img_idx, img_data))
                
                # 使用线程池并行处理图片
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    # 一次性提交所有图片处理任务
                    futures = [
                        executor.submit(
                            self._process_single_image,
                            idx, product_row, img_idx, img_data, media_dir, header, output_dir, category_col_index, output_format, naming_rule, watermark_config
                        )
                        for idx, product_row, img_idx, img_data in all_image_tasks
                    ]
                    
                    # 处理完成的任务
                    for future in as_completed(futures):
                        if self.is_cancelled():
                            log("操作已取消", "WARNING")
                            executor.shutdown(wait=False)
                            return False, "操作已取消", stats
                        
                        mapping_entry = future.result()
                        if mapping_entry:
                            mapping_data.append(mapping_entry)
                            stats['extracted_images'] += 1
                            
                            # 更新进度
                            if progress_callback and stats['total_images'] > 0:
                                progress = (stats['extracted_images'] / stats['total_images']) * 100
                                progress_callback(progress)
                
                # 更新处理行数统计
                stats['processed_rows'] = len(product_rows)
                
                if mapping_data:
                    fieldnames = list(mapping_data[0].keys())
                    
                    # 写入CSV文件
                    mapping_file_path = os.path.join(output_dir, mapping_file)
                    with open(mapping_file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                        writer.writeheader()
                        writer.writerows(mapping_data)
                    
                    log(f"   ✓ 映射关系文件生成成功: {mapping_file_path}", "INFO")
                    log(f"   ✓ 包含 {len(mapping_data)} 条映射记录", "INFO")
                
                log("图片提取完成", "INFO")
                update_progress(100, "图片提取完成")
                return True, "图片提取完成", stats
                
            finally:
                # 清理临时目录
                log(f"✓ 清理临时目录：{temp_dir}", "DEBUG")
                shutil.rmtree(temp_dir)
                
        except Exception as e:
            log(f"提取图片时发生异常：{str(e)}", "ERROR")
            import traceback
            log(traceback.format_exc(), "ERROR")
            return False, f"提取图片时发生异常：{str(e)}", stats


class ExcelImageExtractorGUI:
    """Excel图片提取工具GUI"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("三联实施工具")
        
        # 设置初始窗口大小为屏幕的70%，并居中显示
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        
        # 计算窗口大小（屏幕的70%）
        window_width = int(screen_width * 0.7)
        window_height = int(screen_height * 0.7)
        
        # 计算窗口位置（居中）
        x = int((screen_width - window_width) / 2)
        y = int((screen_height - window_height) / 2)
        
        # 设置窗口大小和位置
        self.root.geometry(f"{window_width}x{window_height}+{x}+{y}")
        self.root.resizable(True, True)
        
        # 设置最小窗口大小
        self.root.minsize(600, 500)
        
        # 定义统一的颜色方案（类属性，可在整个类中使用）
        self.primary_color = "#1E90FF"  # 主色调：蓝色，与参考UI一致
        self.secondary_color = "#333333"  # 辅助色：深灰色
        self.accent_color = "#1E90FF"  # 强调色：蓝色，用于重要操作
        self.background_color = "#FFFFFF"  # 统一的白色背景，与参考UI一致
        self.card_bg = "#FFFFFF"  # 白色卡片背景
        self.border_color = "#D9D9D9"  # 统一的浅灰色边框，与参考UI一致
        self.text_color = "#333333"  # 统一的深灰色文本
        self.text_light = "#666666"  # 统一的浅灰色辅助文本
        self.disabled_color = "#CCCCCC"  # 禁用状态颜色
        self.trough_color = "#F0F0F0"  # 进度条槽颜色
        self.active_bg_color = "#F5F5F5"  # 激活状态背景色
        
        # 应用现代化样式 - 在创建任何控件之前设置
        self.apply_modern_styles()
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建标签页
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)
        
        # 创建Excel图片提取标签页
        self.create_excel_extractor_tab()
    
    def apply_modern_styles(self):
        """应用现代化样式"""
        # 应用现代化样式
        style = ttk.Style()
        
        # 首先设置主题为clam，这是一个支持更多样式自定义的主题
        style.theme_use("clam")
        
        # 使用类属性中的统一颜色方案
        primary_color = self.primary_color
        secondary_color = self.secondary_color
        accent_color = self.accent_color
        background_color = self.background_color
        card_bg = self.card_bg
        border_color = self.border_color
        text_color = self.text_color
        text_light = self.text_light
        disabled_color = self.disabled_color
        trough_color = self.trough_color
        active_bg_color = self.active_bg_color
        
        # 配置卡片样式
        style.configure("Card.TFrame", background=background_color)
        style.configure("CardTitle.TFrame", background=card_bg)
        style.configure("CardContent.TFrame", 
                       background=card_bg, 
                       bordercolor=border_color, 
                       borderwidth=1, 
                       relief=tk.SOLID,
                       padding=15)  # 增加内边距，提升视觉舒适度
        style.configure("InnerFrame.TFrame", background=background_color)
        
        # 配置框架样式
        style.configure("TFrame", background=background_color)
        
        # 配置笔记本样式
        style.configure("TNotebook", background=background_color)
        style.configure("TNotebook.Tab", 
                       background=background_color,
                       foreground=secondary_color,
                       padding=[15, 5],
                       font=("Microsoft YaHei", 10),
                       bordercolor=border_color,
                       borderwidth=1)
        style.map("TNotebook.Tab", 
                 background=[("selected", card_bg), ("active", active_bg_color)],
                 foreground=[("selected", primary_color), ("active", primary_color)],
                 bordercolor=[("selected", primary_color), ("active", primary_color)])
        
        # 配置标签样式 - 调整文字背景色
        style.configure("TLabel", 
                       background=card_bg,
                       foreground=text_color,
                       font=("Microsoft YaHei", 10))
        
        # 配置输入框样式 - 调整文字背景色
        style.configure("TEntry", 
                       fieldbackground=card_bg,
                       foreground=text_color,
                       bordercolor=border_color,
                       borderwidth=1,
                       relief=tk.FLAT,
                       padding=6,
                       font=("Microsoft YaHei", 10))
        
        # 配置组合框样式 - 调整文字背景色
        style.configure("TCombobox", 
                       fieldbackground=card_bg,
                       foreground=text_color,
                       bordercolor=border_color,
                       borderwidth=1,
                       relief=tk.FLAT,
                       padding=6,
                       font=("Microsoft YaHei", 10))
        
        # 配置复选框样式 - 调整文字背景色
        style.configure("TCheckbutton", 
                       background=card_bg,
                       foreground=text_color,
                       padding=6,
                       font=("Microsoft YaHei", 10))
        
        # 配置单选按钮样式 - 调整文字背景色
        style.configure("TRadiobutton", 
                       background=card_bg,
                       foreground=text_color,
                       padding=6,
                       font=("Microsoft YaHei", 10))
        
        # 配置按钮样式 - 现代化扁平设计
        style.configure("Primary.TButton", 
                       foreground=card_bg, 
                       background=primary_color, 
                       bordercolor=primary_color, 
                       borderwidth=0, 
                       relief=tk.FLAT, 
                       padding=8,  # 增加内边距，提升点击区域
                       font=("Microsoft YaHei", 10))  # 使用更清晰的字体
        style.map("Primary.TButton", 
                 background=[("active", primary_color), ("disabled", disabled_color)],
                 bordercolor=[("active", primary_color), ("disabled", disabled_color)],
                 foreground=[("disabled", card_bg)],
                 relief=[("pressed", tk.FLAT), ("active", tk.FLAT)])
        
        style.configure("Toggle.TButton", 
                       foreground=secondary_color, 
                       background=card_bg, 
                       bordercolor=border_color, 
                       borderwidth=0, 
                       relief=tk.FLAT, 
                       font=("Arial", 9), 
                       padding=6)
        style.map("Toggle.TButton", 
                 background=[("active", active_bg_color), ("hover", background_color)],
                 bordercolor=[("active", primary_color), ("hover", primary_color)],
                 relief=[("pressed", tk.FLAT), ("active", tk.FLAT)])
        
        # 配置普通按钮样式
        style.configure("TButton", 
                       foreground=primary_color, 
                       background=card_bg, 
                       bordercolor=primary_color, 
                       borderwidth=1, 
                       relief=tk.SOLID, 
                       padding=8,  # 增加内边距
                       font=("Microsoft YaHei", 10))
        style.map("TButton", 
                 background=[("active", primary_color), ("hover", active_bg_color)],
                 foreground=[("active", card_bg), ("hover", primary_color)],
                 bordercolor=[("active", primary_color), ("hover", primary_color)],
                 relief=[("pressed", tk.SOLID), ("active", tk.SOLID)])
        
        # 配置标签样式
        style.configure("CardTitle.TLabel", 
                       foreground=secondary_color, 
                       font=("Microsoft YaHei", 12, "bold"))  # 增大字号
        
        # 配置进度条样式
        style.configure("TProgressbar", 
                       background=primary_color,  # 使用主色调作为进度条颜色
                       troughcolor=trough_color, 
                       bordercolor=border_color, 
                       borderwidth=1, 
                       relief=tk.FLAT)
        
        # 配置组合框样式
        style.configure("TCombobox", 
                       background=card_bg, 
                       foreground=text_color, 
                       bordercolor=border_color, 
                       borderwidth=1, 
                       relief=tk.FLAT, 
                       padding=6,  # 增加内边距
                       font=("Microsoft YaHei", 10))
        style.map("TCombobox", 
                 bordercolor=[("focus", primary_color), ("hover", primary_color)],
                 fieldbackground=[("focus", card_bg), ("hover", card_bg)],
                 foreground=[("disabled", text_light)])
        
        # 配置输入框样式
        style.configure("TEntry", 
                       background=card_bg, 
                       foreground=text_color, 
                       bordercolor=border_color, 
                       borderwidth=1, 
                       relief=tk.FLAT, 
                       padding=6,  # 增加内边距
                       font=("Microsoft YaHei", 10))
        style.map("TEntry", 
                 bordercolor=[("focus", primary_color), ("hover", primary_color)],
                 fieldbackground=[("focus", card_bg), ("hover", card_bg)],
                 foreground=[("disabled", text_light)])
        
        # 配置复选框样式
        style.configure("TCheckbutton", 
                       background=card_bg, 
                       foreground=text_color, 
                       bordercolor=border_color, 
                       borderwidth=0, 
                       relief=tk.FLAT, 
                       padding=6,  # 增加内边距
                       font=("Microsoft YaHei", 10))
        style.map("TCheckbutton", 
                 background=[("active", card_bg), ("hover", card_bg)],
                 foreground=[("active", primary_color), ("hover", primary_color)])
        
        # 配置单选按钮样式
        style.configure("TRadiobutton", 
                       background=card_bg, 
                       foreground=text_color, 
                       bordercolor=border_color, 
                       borderwidth=0, 
                       relief=tk.FLAT, 
                       padding=6,  # 增加内边距
                       font=("Microsoft YaHei", 10))
        style.map("TRadiobutton", 
                 background=[("active", card_bg), ("hover", card_bg)],
                 foreground=[("active", primary_color), ("hover", primary_color)])
        
        # 配置标签框架样式
        style.configure("TLabelframe", 
                       background=background_color, 
                       bordercolor=border_color, 
                       borderwidth=1, 
                       relief=tk.FLAT)
        style.configure("TLabelframe.Label", 
                       foreground=secondary_color, 
                       font=('Microsoft YaHei', 10, 'bold'), 
                       background=background_color)
        
        # 配置笔记本样式
        style.configure("TNotebook", background=background_color)
        style.configure("TNotebook.Tab", 
                       background=background_color, 
                       foreground=secondary_color, 
                       padding=[15, 5], 
                       font=("Microsoft YaHei", 10))
        style.map("TNotebook.Tab", 
                 background=[("selected", card_bg), ("active", active_bg_color)],
                 foreground=[("selected", primary_color), ("active", primary_color)])
        
        # 配置滚动栏样式
        style.configure("TScrollbar", 
                       background=background_color,
                       troughcolor=trough_color,
                       bordercolor=border_color,
                       arrowcolor=secondary_color,
                       borderwidth=1)
        style.map("TScrollbar", 
                 background=[("active", primary_color), ("hover", primary_color)],
                 bordercolor=[("active", primary_color), ("hover", primary_color)],
                 arrowcolor=[("active", card_bg), ("hover", card_bg)])
        
        # 设置主窗口背景色
        self.root.configure(bg=background_color)
    
    def create_collapsible_frame(self, parent, title):
        """创建可折叠的现代化卡片式框架
        
        Args:
            parent: 父容器
            title: 框架标题
            
        Returns:
            tuple: (frame, content_frame, toggle_var, toggle_button) - 外部框架、内部内容框架、折叠状态变量和切换按钮
                       """
        # 创建卡片式框架
        card_frame = ttk.Frame(parent, relief=tk.FLAT, borderwidth=0, padding=0, style='Card.TFrame')
        card_frame.pack(fill=tk.X, pady=8, padx=4)
        
        # 创建卡片标题栏
        title_frame = ttk.Frame(card_frame, style='CardTitle.TFrame')
        title_frame.pack(fill=tk.X, pady=0)
        
        # 添加标题
        title_label = ttk.Label(title_frame, text=title, style='CardTitle.TLabel')
        title_label.pack(side=tk.LEFT, padx=15, pady=10)
        
        # 添加折叠/展开按钮
        toggle_var = tk.BooleanVar(value=True)
        toggle_button = ttk.Button(title_frame, text="▼", width=2, command=lambda: self.toggle_frame(card_frame, content_frame, toggle_var, toggle_button), 
                                  style='Toggle.TButton')
        toggle_button.pack(side=tk.RIGHT, padx=10, pady=5)
        
        # 创建内部内容框架
        content_frame = ttk.Frame(card_frame, relief=tk.SOLID, borderwidth=1, padding=15, 
                                style='CardContent.TFrame')
        
        # 根据初始状态设置框架
        if toggle_var.get():
            content_frame.pack(fill=tk.X, expand=True)
            toggle_button.config(text="▼")
        else:
            content_frame.pack_forget()
            toggle_button.config(text="▶")
        
        return card_frame, content_frame, toggle_var, toggle_button
    
    def toggle_frame(self, card_frame, content_frame, toggle_var, toggle_button, force_state=None):
        """切换或设置框架的折叠/展开状态
        
        Args:
            card_frame: 外部卡片框架
            content_frame: 内部内容框架
            toggle_var: 折叠状态变量
            toggle_button: 切换按钮
            force_state: 强制设置状态，True为展开，False为折叠，None为切换
        """
        if force_state is not None:
            # 强制设置状态
            new_state = force_state
        else:
            # 切换状态
            current_state = toggle_var.get()
            new_state = not current_state
        
        if new_state:
            # 展开框架
            content_frame.pack(fill=tk.X, expand=True)
            toggle_button.config(text="▼")
        else:
            # 折叠框架
            content_frame.pack_forget()
            toggle_button.config(text="▶")
        
        # 更新状态变量
        toggle_var.set(new_state)
    
    def create_modern_frame(self, parent, title):
        """创建现代化的卡片式框架
        
        Args:
            parent: 父容器
            title: 框架标题
            
        Returns:
            tuple: (frame, content_frame) - 外部框架和内部内容框架
        """
        # 创建卡片式框架
        card_frame = ttk.Frame(parent, relief=tk.FLAT, borderwidth=0, padding=0, style='Card.TFrame')
        card_frame.pack(fill=tk.X, pady=8, padx=4)
        
        # 创建卡片标题栏
        title_frame = ttk.Frame(card_frame, style='CardTitle.TFrame')
        title_frame.pack(fill=tk.X, pady=0)
        
        # 添加标题
        title_label = ttk.Label(title_frame, text=title, style='CardTitle.TLabel')
        title_label.pack(side=tk.LEFT, padx=15, pady=10)
        
        # 创建内部内容框架
        content_frame = ttk.Frame(card_frame, relief=tk.SOLID, borderwidth=1, padding=15, 
                                style='CardContent.TFrame')
        content_frame.pack(fill=tk.X, expand=True)
        
        return card_frame, content_frame
    
    def create_excel_extractor_tab(self):
        """创建Excel图片提取标签页"""
        tab = ttk.Frame(self.notebook)
        self.notebook.add(tab, text="Excel图片提取")
        
        # 使用统一的样式
        tab.configure(style="InnerFrame.TFrame")
        
        # 创建可滚动的主容器
        main_canvas = tk.Canvas(tab, bg=self.background_color)
        main_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 添加垂直滚动条
        main_scrollbar = ttk.Scrollbar(tab, orient=tk.VERTICAL, command=main_canvas.yview)
        main_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # 配置画布
        main_canvas.configure(yscrollcommand=main_scrollbar.set)
        
        # 创建内部框架，用于放置所有内容
        inner_frame = ttk.Frame(main_canvas, padding="10", style="InnerFrame.TFrame")
        # 保存窗口ID
        window_id = main_canvas.create_window((0, 0), window=inner_frame, anchor="nw", tags="inner_frame")
        
        # 绑定画布大小变化事件，确保内容能适应窗口宽度
        def on_canvas_configure(event):
            # 设置内部框架宽度与画布一致
            main_canvas.itemconfig(window_id, width=event.width)
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        
        main_canvas.bind('<Configure>', on_canvas_configure)
        
        # 绑定内部框架大小变化事件，更新滚动区域
        def on_inner_frame_configure(event):
            main_canvas.configure(scrollregion=main_canvas.bbox("all"))
        
        inner_frame.bind('<Configure>', on_inner_frame_configure)
        
        # 绑定鼠标滚轮事件，实现滚动功能
        def on_mouse_wheel(event):
            # Windows平台
            if event.delta:
                main_canvas.yview_scroll(int(-1*(event.delta/120)), "units")
            # Linux/macOS平台
            else:
                main_canvas.yview_scroll(int(-1*event.num), "units")
        
        # 为Canvas绑定鼠标滚轮事件
        main_canvas.bind_all("<MouseWheel>", on_mouse_wheel)  # Windows
        main_canvas.bind_all("<Button-4>", on_mouse_wheel)    # Linux/macOS - 向上滚动
        main_canvas.bind_all("<Button-5>", on_mouse_wheel)    # Linux/macOS - 向下滚动
        
        # 创建文件选择区域（可折叠），默认折叠
        file_frame, file_content_frame, toggle_var, toggle_button = self.create_collapsible_frame(inner_frame, "文件选择")
        # 设置默认折叠状态
        toggle_var.set(False)
        self.toggle_frame(file_frame, file_content_frame, toggle_var, toggle_button, force_state=False)
        
        # 设置网格布局，确保控件对齐
        file_content_frame.columnconfigure(1, weight=1)  # 输入框列
        file_content_frame.columnconfigure(2, minsize=80)  # 按钮列
        
        # 统一间距设置
        padx = 10
        pady = 8
        
        # Excel文件选择
        ttk.Label(file_content_frame, text="Excel文件：", width=10, anchor=tk.E).grid(row=0, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.excel_path = tk.StringVar()
        ttk.Entry(file_content_frame, textvariable=self.excel_path).grid(row=0, column=1, padx=(0, padx), pady=pady, sticky=tk.EW)
        ttk.Button(file_content_frame, text="浏览", width=8, command=self.browse_excel, style="Primary.TButton").grid(row=0, column=2, pady=pady, padx=padx)
        
        # 输出目录选择
        ttk.Label(file_content_frame, text="输出目录：", width=10, anchor=tk.E).grid(row=1, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.output_dir = tk.StringVar()
        ttk.Entry(file_content_frame, textvariable=self.output_dir).grid(row=1, column=1, padx=(0, padx), pady=pady, sticky=tk.EW)
        ttk.Button(file_content_frame, text="浏览", width=8, command=self.browse_output, style="Primary.TButton").grid(row=1, column=2, pady=pady, padx=padx)
        
        # 映射文件名
        ttk.Label(file_content_frame, text="映射文件：", width=10, anchor=tk.E).grid(row=2, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.mapping_file = tk.StringVar(value="image_mapping.csv")
        ttk.Entry(file_content_frame, textvariable=self.mapping_file).grid(row=2, column=1, columnspan=2, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        # 命名规则
        ttk.Label(file_content_frame, text="命名规则：", width=10, anchor=tk.E).grid(row=3, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.naming_rule = tk.StringVar(value="{商品标识}_row{行号}_{序号}")
        ttk.Entry(file_content_frame, textvariable=self.naming_rule).grid(row=3, column=1, columnspan=2, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        # 支持变量说明
        ttk.Label(file_content_frame, text="支持变量：{商品标识}, {行号}, {序号}, {扩展名}", 
                 font=('Arial', 9), foreground='#7f8c8d', anchor=tk.W).grid(
                 row=4, column=0, columnspan=3, sticky=tk.W, padx=padx, pady=(0, pady))
        
        # 图片格式选择
        ttk.Label(file_content_frame, text="输出格式：", width=10, anchor=tk.E).grid(row=5, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.image_format = tk.StringVar(value="保持原格式")
        format_options = ["保持原格式", "JPG", "PNG", "BMP", "GIF"]
        ttk.Combobox(file_content_frame, textvariable=self.image_format, values=format_options, state="readonly").grid(
                 row=5, column=1, columnspan=2, padx=(0, padx), pady=pady, sticky=tk.EW)
        ttk.Label(file_content_frame, text="选择提取后图片的格式", 
                 font=('Arial', 9), foreground='#7f8c8d', anchor=tk.W).grid(
                 row=6, column=0, columnspan=3, sticky=tk.W, padx=padx, pady=(0, pady))
        
        # 水印配置选项（可折叠）
        watermark_frame, watermark_content_frame, watermark_toggle_var, watermark_toggle_button = self.create_collapsible_frame(inner_frame, "水印配置")
        # 设置默认折叠状态
        watermark_toggle_var.set(False)
        self.toggle_frame(watermark_frame, watermark_content_frame, watermark_toggle_var, watermark_toggle_button, force_state=False)
        
        # 水印开关
        self.watermark_enabled = tk.BooleanVar(value=False)
        ttk.Checkbutton(watermark_content_frame, text="启用水印功能", variable=self.watermark_enabled, command=self.toggle_watermark_options).pack(anchor=tk.W, pady=pady, padx=padx)
        
        # 水印配置区域（默认隐藏）
        self.watermark_config_frame = ttk.Frame(watermark_content_frame, padding="10", style="InnerFrame.TFrame")
        
        # 设置网格布局，确保控件对齐
        self.watermark_config_frame.columnconfigure(1, weight=1)
        self.watermark_config_frame.columnconfigure(3, weight=1)
        
        # 水印位置选择 - 调整为左对齐，增加间距
        ttk.Label(self.watermark_config_frame, text="水印位置：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=10, padx=5)
        self.watermark_position = tk.StringVar(value="右下")
        position_frame = ttk.Frame(self.watermark_config_frame, style="InnerFrame.TFrame")
        position_frame.grid(row=0, column=1, columnspan=5, padx=5, pady=10, sticky=tk.W)
        ttk.Radiobutton(position_frame, text="左上", variable=self.watermark_position, value="左上").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(position_frame, text="右上", variable=self.watermark_position, value="右上").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(position_frame, text="左下", variable=self.watermark_position, value="左下").pack(side=tk.LEFT, padx=10)
        ttk.Radiobutton(position_frame, text="右下", variable=self.watermark_position, value="右下").pack(side=tk.LEFT, padx=10)
        
        # 水印类型选择 - 简化布局，直接使用grid
        ttk.Label(self.watermark_config_frame, text="水印类型：", width=10, anchor=tk.W).grid(row=1, column=0, sticky=tk.W, pady=10, padx=5)
        self.watermark_type = tk.StringVar(value="固定文本")
        type_options = ["固定图片", "固定文本", "日期", "图片名称"]
        type_combobox = ttk.Combobox(self.watermark_config_frame, textvariable=self.watermark_type, values=type_options, state="readonly", width=15)
        type_combobox.grid(row=1, column=1, padx=5, pady=10, sticky=tk.W)
        ttk.Button(self.watermark_config_frame, text="刷新", width=8, command=self.update_watermark_options).grid(row=1, column=2, padx=10, pady=10, sticky=tk.W)
        
        # 水印内容配置区域 - 增加间距
        self.watermark_content_frame = ttk.Frame(self.watermark_config_frame, style="InnerFrame.TFrame")
        self.watermark_content_frame.grid(row=2, column=0, columnspan=6, pady=10, padx=5, sticky=tk.W)
        self.update_watermark_options()
        
        # 水印样式设置 - 调整内边距和间距
        style_frame = ttk.LabelFrame(self.watermark_config_frame, text="样式设置", padding="15")
        style_frame.grid(row=3, column=0, columnspan=6, pady=10, padx=5, sticky=tk.EW)
        
        # 设置样式框架的网格布局，使用更合理的列配置
        style_frame.columnconfigure(1, weight=2)
        style_frame.columnconfigure(3, weight=1)
        style_frame.columnconfigure(5, weight=1)
        style_frame.columnconfigure(7, weight=1)
        style_frame.columnconfigure(9, weight=1)
        
        # 文本颜色设置 - 调整标签对齐方式和间距
        ttk.Label(style_frame, text="文本颜色：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=10, padx=5)
        self.text_color = tk.StringVar(value="#808080")
        color_frame = ttk.Frame(style_frame, style="InnerFrame.TFrame")
        color_frame.grid(row=0, column=1, padx=5, pady=10, sticky=tk.W)
        ttk.Entry(color_frame, textvariable=self.text_color, width=12).pack(side=tk.LEFT, padx=0)
        ttk.Button(color_frame, text="选择", width=8, command=self.choose_color).pack(side=tk.LEFT, padx=10)
        
        # 字体大小设置 - 调整标签对齐方式和间距
        ttk.Label(style_frame, text="字体大小：", width=10, anchor=tk.W).grid(row=0, column=2, sticky=tk.W, pady=10, padx=5)
        self.font_size = tk.IntVar(value=20)
        font_size_frame = ttk.Frame(style_frame, style="InnerFrame.TFrame")
        font_size_frame.grid(row=0, column=3, padx=5, pady=10, sticky=tk.W)
        ttk.Spinbox(font_size_frame, from_=10, to=100, textvariable=self.font_size, width=8).pack(side=tk.LEFT, padx=0)
        ttk.Label(font_size_frame, text="px", font=('Arial', 9)).pack(side=tk.LEFT, padx=5)
        
        # 缩放比例设置 - 调整标签对齐方式和间距
        ttk.Label(style_frame, text="缩放比例：", width=10, anchor=tk.W).grid(row=0, column=4, sticky=tk.W, pady=10, padx=5)
        self.watermark_scale = tk.IntVar(value=25)
        scale_frame = ttk.Frame(style_frame, style="InnerFrame.TFrame")
        scale_frame.grid(row=0, column=5, padx=5, pady=10, sticky=tk.W)
        ttk.Spinbox(scale_frame, from_=1, to=100, textvariable=self.watermark_scale, width=8).pack(side=tk.LEFT, padx=0)
        ttk.Label(scale_frame, text="%", font=('Arial', 9)).pack(side=tk.LEFT, padx=5)
        
        # 透明度设置 - 调整标签对齐方式和间距
        ttk.Label(style_frame, text="透明度：", width=10, anchor=tk.W).grid(row=0, column=6, sticky=tk.W, pady=10, padx=5)
        self.watermark_opacity = tk.IntVar(value=100)
        opacity_frame = ttk.Frame(style_frame, style="InnerFrame.TFrame")
        opacity_frame.grid(row=0, column=7, padx=5, pady=10, sticky=tk.W)
        ttk.Spinbox(opacity_frame, from_=1, to=100, textvariable=self.watermark_opacity, width=8).pack(side=tk.LEFT, padx=0)
        ttk.Label(opacity_frame, text="%", font=('Arial', 9)).pack(side=tk.LEFT, padx=5)
        
        # 字体选择设置 - 单独一行，宽度更宽
        ttk.Label(style_frame, text="字体：", width=10, anchor=tk.W).grid(row=1, column=0, sticky=tk.W, pady=10, padx=5)
        self.font_family = tk.StringVar(value="simhei.ttf")
        # 创建字体名称映射，显示中文名称
        self.font_mapping = {
            '黑体': 'simhei.ttf',
            '宋体': 'simsun.ttc',
            '微软雅黑': 'msyh.ttc',
            '微软雅黑粗体': 'msyhbd.ttc',
            'Arial': 'arial.ttf'
        }
        # 显示中文名称
        font_options = list(self.font_mapping.keys())
        self.font_family_display = tk.StringVar(value="黑体")
        font_combobox = ttk.Combobox(style_frame, textvariable=self.font_family_display, values=font_options, state="readonly", width=60)
        font_combobox.grid(row=1, column=1, columnspan=9, padx=5, pady=10, sticky=tk.W)
        
        # 分类提取选项（可折叠）
        category_frame, category_content_frame, category_toggle_var, category_toggle_button = self.create_collapsible_frame(inner_frame, "分类提取")
        # 设置默认折叠状态
        category_toggle_var.set(False)
        self.toggle_frame(category_frame, category_content_frame, category_toggle_var, category_toggle_button, force_state=False)
        
        # 设置网格布局，确保控件对齐
        category_content_frame.columnconfigure(1, weight=1)
        category_content_frame.columnconfigure(3, weight=1)
        
        # 分类列名设置
        ttk.Label(category_content_frame, text="分类列名：", width=10, anchor=tk.E).grid(row=0, column=0, sticky=tk.E, pady=pady, padx=padx)
        self.category_column = tk.StringVar()
        ttk.Entry(category_content_frame, textvariable=self.category_column).grid(row=0, column=1, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        # 分类值设置
        ttk.Label(category_content_frame, text="分类值：", width=10, anchor=tk.E).grid(row=0, column=2, sticky=tk.E, pady=pady, padx=padx)
        self.category_values = tk.StringVar()
        ttk.Entry(category_content_frame, textvariable=self.category_values).grid(row=0, column=3, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        # 分类值说明
        ttk.Label(category_content_frame, text="多个值用逗号分隔", 
                 font=('Arial', 9), foreground='#7f8c8d', anchor=tk.W).grid(
                 row=1, column=0, columnspan=4, sticky=tk.W, padx=padx, pady=(0, pady))
        
        # 创建按钮区域
        button_frame = ttk.Frame(inner_frame, padding="10", style="InnerFrame.TFrame")
        button_frame.pack(fill=tk.X, pady=pady)
        
        # 使用网格布局确保按钮对齐
        button_frame.columnconfigure(0, weight=1)
        button_frame.columnconfigure(1, weight=1)
        button_frame.columnconfigure(2, weight=1)
        
        # 空标签用于左侧对齐
        ttk.Label(button_frame, text="").grid(row=0, column=0, sticky=tk.W)
        
        # 按钮容器
        button_container = ttk.Frame(button_frame, style="InnerFrame.TFrame")
        button_container.grid(row=0, column=1, sticky=tk.NSEW)
        
        self.start_extract_button = ttk.Button(button_container, text="开始提取", command=self.start_extraction, width=15, style="Primary.TButton")
        self.start_extract_button.pack(side=tk.LEFT, padx=15)
        
        self.cancel_extract_button = ttk.Button(button_container, text="取消", command=self.cancel_extraction, width=15, state=tk.DISABLED, style="TButton")
        self.cancel_extract_button.pack(side=tk.LEFT, padx=15)
        
        # 空标签用于右侧对齐
        ttk.Label(button_frame, text="").grid(row=0, column=2, sticky=tk.E)
        
        # 创建进度区域
        progress_frame = ttk.LabelFrame(inner_frame, text="提取进度", padding="15")
        progress_frame.pack(fill=tk.X, pady=pady)
        
        self.extract_progress_var = tk.DoubleVar()
        self.extract_progress_bar = ttk.Progressbar(progress_frame, variable=self.extract_progress_var, maximum=100)
        self.extract_progress_bar.pack(fill=tk.X, pady=10)
        
        self.extract_progress_label = ttk.Label(progress_frame, text="准备就绪", anchor=tk.CENTER)
        self.extract_progress_label.pack(pady=5)
        
        # 创建日志区域
        log_frame = ttk.LabelFrame(inner_frame, text="提取日志", padding="15")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=pady)
        
        # 创建日志文本框
        self.extract_log_text = tk.Text(log_frame, height=12, wrap=tk.WORD, 
                                      font=('Consolas', 9), 
                                      bg=self.card_bg, 
                                      borderwidth=1, 
                                      relief=tk.SUNKEN)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.extract_log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.extract_log_text.config(yscrollcommand=scrollbar.set)
        
        # 将日志文本框添加到日志框架中
        self.extract_log_text.pack(fill=tk.BOTH, expand=True)
        
        # 禁用文本框编辑
        self.extract_log_text.config(state=tk.DISABLED)
    
    def browse_excel(self):
        """浏览选择Excel文件"""
        file_path = filedialog.askopenfilename(
            title="选择Excel文件",
            filetypes=[("Excel文件", "*.xlsx *.xlsm"), ("所有文件", "*.*")]
        )
        if file_path:
            self.excel_path.set(file_path)
    
    def browse_output(self):
        """浏览选择输出目录"""
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.output_dir.set(dir_path)
    
    def log_extract(self, message, level="INFO"):
        """添加提取日志，支持分级日志
        
        Args:
            message (str): 日志消息
            level (str): 日志级别，支持DEBUG、INFO、WARNING、ERROR
        """
        from datetime import datetime
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        log_line = f"[{timestamp}] [{level}] [{self.__class__.__name__}] {message}"
        
        self.extract_log_text.config(state=tk.NORMAL)
        self.extract_log_text.insert(tk.END, log_line + "\n")
        self.extract_log_text.see(tk.END)
        self.extract_log_text.config(state=tk.DISABLED)
        self.root.update_idletasks()
    
    def start_extraction(self):
        """开始提取图片"""
        # 验证输入
        excel_path = self.excel_path.get().strip()
        output_dir = self.output_dir.get().strip()
        mapping_file = self.mapping_file.get().strip()
        
        if not excel_path:
            messagebox.showerror("错误", "请选择Excel文件")
            return
        
        if not output_dir:
            messagebox.showerror("错误", "请选择输出目录")
            return
        
        if not mapping_file:
            messagebox.showerror("错误", "请输入映射文件名")
            return
        
        # 禁用开始按钮，启用取消按钮
        self.start_extract_button.config(state=tk.DISABLED)
        self.cancel_extract_button.config(state=tk.NORMAL)
        
        # 清空日志和进度
        self.extract_log_text.config(state=tk.NORMAL)
        self.extract_log_text.delete(1.0, tk.END)
        self.extract_log_text.config(state=tk.DISABLED)
        self.extract_progress_var.set(0)
        self.extract_progress_label.config(text="准备开始提取")
        
        # 获取分类提取参数
        category_column = self.category_column.get().strip() or None
        category_values_str = self.category_values.get().strip()
        category_values = [v.strip() for v in category_values_str.split(',')] if category_values_str else None
        
        # 获取图片格式参数
        output_format = self.image_format.get().strip()
        
        # 获取水印配置参数
        watermark_enabled = self.watermark_enabled.get()
        # 获取实际的字体文件名
        font_family_display = self.font_family_display.get()
        font_family = self.font_mapping[font_family_display]
        
        watermark_config = {
            'enabled': watermark_enabled,
            'position': self.watermark_position.get(),
            'type': self.watermark_type.get(),
            'text_color': self.text_color.get(),
            'font_size': self.font_size.get(),
            'font_family': font_family,
            'scale': self.watermark_scale.get(),
            'opacity': self.watermark_opacity.get()
        }
        
        # 根据水印类型添加相应的配置
        if watermark_config['type'] == "固定图片":
            # 对于固定图片水印，获取图片路径
            watermark_config['image_path'] = getattr(self, 'watermark_image_path', tk.StringVar(value="")).get()
        elif watermark_config['type'] == "固定文本":
            # 对于固定文本水印，获取文本内容
            watermark_config['text'] = getattr(self, 'watermark_text', tk.StringVar(value="三联实施工具")).get()
        elif watermark_config['type'] == "日期":
            # 对于日期水印，获取日期格式
            watermark_config['date_format'] = getattr(self, 'date_format', tk.StringVar(value="YYYY-MM-DD")).get()
        elif watermark_config['type'] == "图片名称":
            # 图片名称水印不需要额外配置，在调用时设置
            pass
        
        # 创建提取器实例
        self.extractor = ExcelImageExtractor()
        
        # 在新线程中执行提取任务，避免阻塞GUI
        threading.Thread(
            target=self.extract_images,
            args=(excel_path, output_dir, mapping_file, self.naming_rule.get(), category_column, category_values, output_format, watermark_config),
            daemon=True
        ).start()
    
    def cancel_extraction(self):
        """取消提取任务"""
        if hasattr(self, 'extractor'):
            self.extractor.cancel()
        self.log_extract("用户取消了提取任务")
        self.extract_progress_var.set(0)
        self.extract_progress_label.config(text="提取已取消")
        self.start_extract_button.config(state=tk.NORMAL)
        self.cancel_extract_button.config(state=tk.DISABLED)
    
    def toggle_watermark_options(self):
        """切换水印配置选项的显示/隐藏"""
        if self.watermark_enabled.get():
            self.watermark_config_frame.pack(fill=tk.X, expand=True, pady=5)
        else:
            self.watermark_config_frame.pack_forget()
    
    def update_watermark_options(self):
        """更新水印选项"""
        self.update_watermark_content_options()
    
    def update_watermark_content_options(self):
        """根据水印类型更新水印内容选项"""
        # 清空现有内容
        for widget in self.watermark_content_frame.winfo_children():
            widget.destroy()
        
        # 设置网格布局，确保控件响应式
        self.watermark_content_frame.columnconfigure(1, weight=1)  # 输入框列
        self.watermark_content_frame.columnconfigure(2, minsize=80)  # 按钮列
        
        # 定义间距变量
        padx = 10
        pady = 8
        
        watermark_type = self.watermark_type.get()
        
        if watermark_type == "固定图片":
            # 固定图片水印选项
            ttk.Label(self.watermark_content_frame, text="水印图片：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=pady, padx=padx)
            self.watermark_image_path = tk.StringVar()
            ttk.Entry(self.watermark_content_frame, textvariable=self.watermark_image_path).grid(row=0, column=1, padx=(0, padx), pady=pady, sticky=tk.EW)
            ttk.Button(self.watermark_content_frame, text="浏览", command=self.browse_watermark_image).grid(row=0, column=2, pady=pady, padx=padx)
        
        elif watermark_type == "固定文本":
            # 固定文本水印选项
            ttk.Label(self.watermark_content_frame, text="水印文本：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=pady, padx=padx)
            self.watermark_text = tk.StringVar(value="三联实施工具")
            ttk.Entry(self.watermark_content_frame, textvariable=self.watermark_text).grid(row=0, column=1, columnspan=2, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        elif watermark_type == "日期":
            # 日期水印选项
            ttk.Label(self.watermark_content_frame, text="日期格式：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=pady, padx=padx)
            self.date_format = tk.StringVar(value="YYYY-MM-DD")
            date_format_options = ["YYYY-MM-DD", "YYYY/MM/DD", "MM-DD-YYYY", "DD/MM/YYYY", "YYYY-MM-DD HH:MM:SS"]
            ttk.Combobox(self.watermark_content_frame, textvariable=self.date_format, values=date_format_options, state="readonly").grid(row=0, column=1, columnspan=2, padx=(0, padx), pady=pady, sticky=tk.EW)
        
        elif watermark_type == "图片名称":
            # 图片名称水印选项
            ttk.Label(self.watermark_content_frame, text="图片名称水印：", width=10, anchor=tk.W).grid(row=0, column=0, sticky=tk.W, pady=pady, padx=padx)
            ttk.Label(self.watermark_content_frame, text="使用当前图片的名称作为水印文本", 
                     font=('Arial', 9), foreground='#7f8c8d', anchor=tk.W).grid(
                     row=0, column=1, columnspan=2, sticky=tk.W, padx=(0, padx), pady=pady)
    
    def browse_watermark_image(self):
        """浏览选择水印图片"""
        file_path = filedialog.askopenfilename(
            title="选择水印图片",
            filetypes=[("图片文件", "*.png *.jpg *.jpeg *.bmp *.gif"), ("所有文件", "*.*")]
        )
        if file_path:
            self.watermark_image_path.set(file_path)
    
    def choose_color(self):
        """选择颜色"""
        from tkinter import colorchooser
        
        # 获取当前颜色
        current_color = self.text_color.get()
        
        # 打开颜色选择器
        color_code = colorchooser.askcolor(title="选择文本颜色", initialcolor=current_color)
        
        # 如果用户选择了颜色
        if color_code and color_code[1]:
            # 更新文本颜色
            self.text_color.set(color_code[1])
    
    def update_progress(self, progress):
        """更新进度条
        
        Args:
            progress (float): 进度值，0-100
        """
        self.extract_progress_var.set(progress)
        self.extract_progress_label.config(text=f"提取进度：{int(progress)}%")
        self.root.update_idletasks()
    
    def extract_images(self, excel_path, output_dir, mapping_file, naming_rule, category_column, category_values, output_format, watermark_config):
        """提取Excel中的图片"""
        try:
            self.log_extract("=== 开始Excel图片提取 ===", "INFO")
            self.log_extract(f"Excel文件：{excel_path}", "INFO")
            self.log_extract(f"输出目录：{output_dir}", "INFO")
            self.log_extract(f"映射文件：{mapping_file}", "INFO")
            self.log_extract(f"输出格式：{output_format}", "INFO")
            self.log_extract(f"水印功能：{'启用' if watermark_config['enabled'] else '禁用'}", "INFO")
            
            # 更新进度
            self.extract_progress_var.set(10)
            self.extract_progress_label.config(text="读取Excel数据...")
            self.log_extract("\n1. 读取Excel数据...", "INFO")
            
            # 调用核心提取功能
            self.log_extract(f"[DEBUG] 调用核心提取功能，水印配置: {watermark_config}", "DEBUG")
            success, message, stats = self.extractor.extract_images(
                excel_path, output_dir, mapping_file, naming_rule, category_column, category_values, output_format, watermark_config, self.log_extract, self.update_progress
            )
            
            if success:
                # 更新进度
                self.extract_progress_var.set(100)
                self.extract_progress_label.config(text="提取完成")
                self.log_extract("\n=== Excel图片提取完成 ===", "INFO")
                self.log_extract(f"   共处理 {stats['total_rows']} 个商品行", "INFO")
                self.log_extract(f"   生成 {stats['extracted_images']} 个独立图片文件", "INFO")
                self.log_extract(f"   图片保存目录：{output_dir}", "INFO")
                self.log_extract(f"   映射关系文件：{output_dir}/{mapping_file}", "INFO")
                
                messagebox.showinfo("成功", "图片提取完成！")
            else:
                # 更新进度
                self.extract_progress_var.set(0)
                self.extract_progress_label.config(text="提取失败")
                self.log_extract(f"\n错误：{message}", "ERROR")
                messagebox.showerror("错误", message)
                
        except Exception as e:
            self.log_extract(f"\n错误：提取图片时发生异常 - {str(e)}", "ERROR")
            import traceback
            self.log_extract(traceback.format_exc(), "ERROR")
            messagebox.showerror("错误", f"提取图片时发生异常：{str(e)}")
        finally:
            # 恢复按钮状态
            self.start_extract_button.config(state=tk.NORMAL)
            self.cancel_extract_button.config(state=tk.DISABLED)

def main():
    """主函数"""
    root = tk.Tk()
    app = ExcelImageExtractorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()