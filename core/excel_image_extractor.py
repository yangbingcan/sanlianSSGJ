import os
import zipfile
import shutil
import tempfile
import csv
import xml.etree.ElementTree as ET
from openpyxl import load_workbook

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
    
    def extract_images(self, excel_path, output_dir, mapping_file="image_mapping.csv", naming_rule="{商品标识}_row{行号}_{序号}", category_column=None, category_values=None):
        """
        从Excel文件中提取图片，并按商品行分配图片
        
        Args:
            excel_path (str): Excel文件路径
            output_dir (str): 图片输出目录
            mapping_file (str): 映射关系输出CSV文件
            naming_rule (str): 图片命名规则，支持变量：{商品标识}, {行号}, {序号}, {扩展名}
            category_column (str, optional): 分类列名，用于根据特定列进行分类提取
            category_values (list, optional): 分类值列表，用于根据特定值进行分类提取
            
        Returns:
            tuple: (success, message, stats)
        """
        stats = {
            'total_rows': 0,
            'processed_rows': 0,
            'extracted_images': 0
        }
        
        try:
            # 检查Excel文件是否存在
            if not os.path.exists(excel_path):
                return False, f"错误：Excel文件 '{excel_path}' 不存在", stats
            
            # 检查输出目录，如果不存在则创建
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 验证Excel文件格式
            excel_ext = os.path.splitext(excel_path)[1]
            if excel_ext not in ['.xlsx', '.xlsm']:
                return False, f"错误：仅支持 .xlsx 和 .xlsm 格式的Excel文件，当前文件格式为 '{excel_ext}'", stats
            
            # 1. 读取Excel数据
            wb = load_workbook(excel_path, data_only=True)
            ws = wb.active
            
            max_row = ws.max_row
            stats['total_rows'] = max_row - 1  # 减去表头行
            
            header = [cell.value for cell in ws[1]]
            
            # 查找分类列的索引
            category_col_index = None
            if category_column:
                if category_column in header:
                    category_col_index = header.index(category_column)
                else:
                    return False, f"错误：分类列 '{category_column}' 不存在于表头中", stats
            
            product_rows = []
            for row in ws.iter_rows(min_row=2, max_row=max_row):
                if self.is_cancelled():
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
            
            # 2. 提取嵌入的图片文件
            temp_dir = tempfile.mkdtemp()
            
            try:
                # 将Excel文件复制为zip文件
                zip_path = os.path.join(temp_dir, "temp_excel.zip")
                shutil.copy2(excel_path, zip_path)
                
                # 解压zip文件
                with zipfile.ZipFile(zip_path, 'r') as zip_ref:
                    zip_ref.extractall(temp_dir)
                
                # 检查media目录
                media_dir = os.path.join(temp_dir, 'xl', 'media')
                if not os.path.exists(media_dir):
                    return False, f"警告：未找到 media 目录 ({media_dir})，可能Excel文件中没有嵌入图片", stats
                
                # 获取media目录中的所有图片文件
                media_files = os.listdir(media_dir)
                if not media_files:
                    return False, "警告：media目录中没有图片文件", stats
                
                # 3. 解析绘图XML文件，获取图片位置和映射关系
                # 解析drawing1.xml获取图片位置信息
                drawing_xml_path = os.path.join(temp_dir, 'xl', 'drawings', 'drawing1.xml')
                if os.path.exists(drawing_xml_path):
                    image_info_list = self.parse_drawing_xml(drawing_xml_path)
                    # 按行号排序图片信息
                    image_info_list.sort(key=lambda x: x['row'])
                else:
                    return False, "警告：未找到drawing1.xml文件，无法确定图片位置", stats
                
                # 解析drawing1.xml.rels获取rId到图片文件的映射
                rels_xml_path = os.path.join(temp_dir, 'xl', 'drawings', '_rels', 'drawing1.xml.rels')
                if os.path.exists(rels_xml_path):
                    rid_to_image = self.parse_rels_xml(rels_xml_path)
                else:
                    return False, "警告：未找到drawing1.xml.rels文件，无法建立图片映射关系", stats
                
                # 4. 为每个商品行分配图片
                # 创建行号到图片信息的映射关系
                row_to_images = {}
                for image_info in image_info_list:
                    if self.is_cancelled():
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
                
                # 创建映射关系列表
                mapping_data = []
                
                # 为每个商品行分配图片
                for idx, product_row in enumerate(product_rows):
                    if self.is_cancelled():
                        return False, "操作已取消", stats
                    
                    stats['processed_rows'] = idx + 1
                    
                    row_num = product_row['row_num']
                    row_data = product_row['data']
                    
                    # 使用第一列作为商品标识
                    product_id = row_data[0] if row_data and row_data[0] else f"row_{row_num}"
                    
                    # 检查当前行是否有图片
                    if row_num in row_to_images:
                        # 获取当前行的所有图片信息
                        row_images = row_to_images[row_num]
                        
                        # 为当前行的每个图片生成独立文件
                        for img_idx, img_data in enumerate(row_images):
                            # 获取图片信息和文件名
                            image_info = img_data['image_info']
                            img_filename = img_data['filename']
                            
                            img_path = os.path.join(media_dir, img_filename)
                            
                            # 生成新的图片文件名
                            img_ext = os.path.splitext(img_filename)[1]
                            
                            # 替换命名规则中的变量
                            base_filename = naming_rule
                            base_filename = base_filename.replace("{商品标识}", str(product_id))
                            base_filename = base_filename.replace("{行号}", str(row_num))
                            base_filename = base_filename.replace("{序号}", str(img_idx+1))
                            base_filename = base_filename.replace("{扩展名}", img_ext[1:])  # 移除点号
                            
                            # 替换所有Excel列变量
                            for i, header_name in enumerate(header):
                                if i < len(row_data):
                                    cell_value = str(row_data[i]) if row_data[i] is not None else ""
                                    base_filename = base_filename.replace(f"{{{header_name}}}", cell_value)
                            
                            # 生成最终文件名 - 检查base_filename是否已经包含扩展名
                            if base_filename.lower().endswith(img_ext.lower()):
                                # 如果已经包含扩展名，直接使用
                                new_img_filename = base_filename
                            else:
                                # 否则添加扩展名
                                new_img_filename = f"{base_filename}{img_ext}"
                            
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
                            
                            # 复制图片文件
                            shutil.copy2(img_path, new_img_path)
                            
                            # 构建映射关系数据
                            mapping_entry = {
                                '序号': idx + 1,
                                '行号': row_num,
                                '商品标识': product_id,
                                '原始图片文件名': img_filename,
                                '新图片文件名': new_img_filename,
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
                            
                            mapping_data.append(mapping_entry)
                            stats['extracted_images'] += 1
                    
                # 5. 生成映射关系CSV文件
                if mapping_data:
                    # 获取所有列名
                    fieldnames = list(mapping_data[0].keys())
                    
                    # 写入CSV文件
                    mapping_file_path = os.path.join(output_dir, mapping_file)
                    with open(mapping_file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
                        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                        writer.writeheader()
                        writer.writerows(mapping_data)
                
                return True, "图片提取完成", stats
                
            finally:
                # 清理临时目录
                shutil.rmtree(temp_dir)
                
        except Exception as e:
            return False, f"提取图片时发生异常：{str(e)}", stats
