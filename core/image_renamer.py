import os
import re

class ImageRenamer:
    """图片批量重命名核心类"""
    
    def __init__(self):
        self._is_cancelled = False
        self._rename_history = []  # 保存重命名操作历史，用于撤销功能
    
    def cancel(self):
        """取消当前操作"""
        self._is_cancelled = True
    
    def is_cancelled(self):
        """检查是否已取消"""
        return self._is_cancelled
    
    def get_rename_history(self):
        """
        获取重命名操作历史
        
        Returns:
            list: 重命名操作历史列表，每个元素为dict，包含old_name和new_name
        """
        return self._rename_history
    
    def clear_rename_history(self):
        """清除重命名操作历史"""
        self._rename_history = []
    
    def undo_rename(self, image_dir, history=None):
        """
        撤销重命名操作
        
        Args:
            image_dir (str): 图片目录路径
            history (list, optional): 要撤销的重命名历史记录，如果为None则使用当前实例的历史记录
            
        Returns:
            tuple: (success, message, stats)
        """
        stats = {
            'total_files': 0,
            'restored_files': 0
        }
        
        # 使用指定的历史记录或当前实例的历史记录
        rename_history = history if history is not None else self._rename_history
        
        if not rename_history:
            return False, "没有可撤销的重命名操作", stats
        
        stats['total_files'] = len(rename_history)
        
        # 撤销重命名操作（逆序执行）
        for rename_entry in reversed(rename_history):
            if self.is_cancelled():
                return False, "操作已取消", stats
            
            old_name = rename_entry['old_name']
            new_name = rename_entry['new_name']
            
            # 构建文件路径
            old_path = os.path.join(image_dir, new_name)
            new_path = os.path.join(image_dir, old_name)
            
            # 检查文件是否存在
            if os.path.exists(old_path):
                # 重命名文件（恢复原始名称）
                os.rename(old_path, new_path)
                stats['restored_files'] += 1
        
        # 清除已撤销的历史记录
        if history is None:
            self.clear_rename_history()
        
        return True, f"成功撤销 {stats['restored_files']} 个文件的重命名操作", stats
    
    def preview_rename(self, image_dir, rename_rule, regex_pattern=None, regex_replace=None, sort_by='name', sort_order='asc'):
        """
        预览重命名效果，不实际执行重命名操作
        
        Args:
            image_dir (str): 图片目录路径
            rename_rule (str): 重命名规则，支持变量：{序号}, {原始名称}, {扩展名}
            regex_pattern (str, optional): 正则表达式匹配模式，用于更灵活的文件名匹配和替换
            regex_replace (str, optional): 正则表达式替换字符串，用于替换匹配到的内容
            sort_by (str, optional): 排序方式，可选值：name（文件名）, size（文件大小）, mtime（修改时间）, atime（访问时间）, ctime（创建时间）
            sort_order (str, optional): 排序顺序，可选值：asc（升序）, desc（降序）
            
        Returns:
            tuple: (success, message, preview_data)
        """
        preview_data = []
        
        # 检查目录是否存在
        if not os.path.exists(image_dir):
            return False, f"错误：图片目录 '{image_dir}' 不存在", preview_data
        
        # 获取所有图片文件及其属性
        image_files_with_attrs = []
        for filename in os.listdir(image_dir):
            if self.is_cancelled():
                return False, "操作已取消", preview_data
            
            file_path = os.path.join(image_dir, filename)
            if os.path.isfile(file_path) and filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
                # 获取文件属性
                file_stat = os.stat(file_path)
                image_files_with_attrs.append({
                    'filename': filename,
                    'size': file_stat.st_size,
                    'mtime': file_stat.st_mtime,
                    'atime': file_stat.st_atime,
                    'ctime': file_stat.st_ctime
                })
        
        # 根据指定条件排序
        reverse = (sort_order.lower() == 'desc')
        
        if sort_by == 'name':
            image_files_with_attrs.sort(key=lambda x: x['filename'], reverse=reverse)
        elif sort_by == 'size':
            image_files_with_attrs.sort(key=lambda x: x['size'], reverse=reverse)
        elif sort_by == 'mtime':
            image_files_with_attrs.sort(key=lambda x: x['mtime'], reverse=reverse)
        elif sort_by == 'atime':
            image_files_with_attrs.sort(key=lambda x: x['atime'], reverse=reverse)
        elif sort_by == 'ctime':
            image_files_with_attrs.sort(key=lambda x: x['ctime'], reverse=reverse)
        
        # 生成预览数据
        for idx, img_data in enumerate(image_files_with_attrs):
            filename = img_data['filename']
            name, ext = os.path.splitext(filename)
            ext = ext[1:]  # 移除点号
            
            # 应用正则表达式替换（如果提供）
            processed_name = name
            if regex_pattern and regex_replace:
                try:
                    processed_name = re.sub(regex_pattern, regex_replace, name)
                except re.error as e:
                    return False, f"正则表达式错误：{str(e)}", preview_data
            
            # 提取图片元数据
            exif_data = {}
            try:
                from PIL import Image
                file_path = os.path.join(image_dir, filename)
                with Image.open(file_path) as img:
                    # 提取EXIF信息
                    exif = img._getexif()
                    if exif:
                        # 映射常见EXIF标签到可读名称
                        exif_tags = {
                            36867: '拍摄时间',  # DateTimeOriginal
                            271: '相机制造商',  # Make
                            272: '相机型号',  # Model
                            37387: '曝光时间',  # ExposureTime
                            37383: '光圈值',  # FNumber
                            33434: '感光度',  # ISOSpeedRatings
                            37385: '焦距',  # FocalLength
                            306: '修改时间',  # DateTime
                            282: 'X分辨率',  # XResolution
                            283: 'Y分辨率',  # YResolution
                            296: '分辨率单位',  # ResolutionUnit
                            256: '图片宽度',  # ImageWidth
                            257: '图片高度',  # ImageLength
                        }
                        for tag, value in exif.items():
                            if tag in exif_tags:
                                # 格式化数值类型的EXIF数据
                                if isinstance(value, tuple):
                                    # 处理分数形式的数据（如曝光时间）
                                    if len(value) == 2 and value[1] != 0:
                                        exif_data[exif_tags[tag]] = f"{value[0]}/{value[1]}"
                                    else:
                                        exif_data[exif_tags[tag]] = str(value)
                                else:
                                    exif_data[exif_tags[tag]] = str(value)
            except Exception as e:
                # 提取EXIF信息失败时，忽略并继续
                pass
            
            # 替换命名规则中的变量
            new_name = rename_rule
            new_name = new_name.replace("{序号}", str(idx+1))
            new_name = new_name.replace("{原始名称}", name)
            new_name = new_name.replace("{处理后名称}", processed_name)
            new_name = new_name.replace("{扩展名}", ext)
            
            # 替换EXIF元数据变量
            for exif_key, exif_value in exif_data.items():
                new_name = new_name.replace(f"{{{exif_key}}}", exif_value)
            
            # 生成最终文件名
            new_filename = f"{new_name}.{ext}"
            
            # 添加到预览数据
            preview_data.append({
                'original_name': filename,
                'new_name': new_filename,
                'index': idx+1
            })
        
        return True, f"生成了 {len(preview_data)} 个文件的重命名预览", preview_data
    
    def batch_rename(self, image_dir, rename_rule, regex_pattern=None, regex_replace=None, sort_by='name', sort_order='asc'):
        """
        批量重命名图片文件
        
        Args:
            image_dir (str): 图片目录路径
            rename_rule (str): 重命名规则，支持变量：{序号}, {原始名称}, {扩展名}
            regex_pattern (str, optional): 正则表达式匹配模式，用于更灵活的文件名匹配和替换
            regex_replace (str, optional): 正则表达式替换字符串，用于替换匹配到的内容
            sort_by (str, optional): 排序方式，可选值：name（文件名）, size（文件大小）, mtime（修改时间）, atime（访问时间）, ctime（创建时间）
            sort_order (str, optional): 排序顺序，可选值：asc（升序）, desc（降序）
            
        Returns:
            tuple: (success, message, stats)
        """
        stats = {
            'total_files': 0,
            'renamed_files': 0
        }
        
        try:
            # 检查目录是否存在
            if not os.path.exists(image_dir):
                return False, f"错误：图片目录 '{image_dir}' 不存在", stats
            
            # 获取所有图片文件及其属性
            image_files_with_attrs = []
            for filename in os.listdir(image_dir):
                if self.is_cancelled():
                    return False, "操作已取消", stats
                
                file_path = os.path.join(image_dir, filename)
                if os.path.isfile(file_path) and filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.bmp')):
                    # 获取文件属性
                    file_stat = os.stat(file_path)
                    image_files_with_attrs.append({
                        'filename': filename,
                        'size': file_stat.st_size,
                        'mtime': file_stat.st_mtime,
                        'atime': file_stat.st_atime,
                        'ctime': file_stat.st_ctime
                    })
            
            # 根据指定条件排序
            reverse = (sort_order.lower() == 'desc')
            
            if sort_by == 'name':
                image_files_with_attrs.sort(key=lambda x: x['filename'], reverse=reverse)
            elif sort_by == 'size':
                image_files_with_attrs.sort(key=lambda x: x['size'], reverse=reverse)
            elif sort_by == 'mtime':
                image_files_with_attrs.sort(key=lambda x: x['mtime'], reverse=reverse)
            elif sort_by == 'atime':
                image_files_with_attrs.sort(key=lambda x: x['atime'], reverse=reverse)
            elif sort_by == 'ctime':
                image_files_with_attrs.sort(key=lambda x: x['ctime'], reverse=reverse)
            
            # 提取排序后的文件名列表
            image_files = [img['filename'] for img in image_files_with_attrs]
            
            stats['total_files'] = len(image_files)
            
            # 开始重命名
            for idx, filename in enumerate(image_files):
                if self.is_cancelled():
                    return False, "操作已取消", stats
                
                # 生成新文件名
                old_path = os.path.join(image_dir, filename)
                name, ext = os.path.splitext(filename)
                ext = ext[1:]  # 移除点号
                
                # 应用正则表达式替换（如果提供）
                processed_name = name
                if regex_pattern and regex_replace:
                    try:
                        processed_name = re.sub(regex_pattern, regex_replace, name)
                    except re.error as e:
                        return False, f"正则表达式错误：{str(e)}", stats
                
                # 提取图片元数据
                exif_data = {}
                try:
                    from PIL import Image
                    with Image.open(old_path) as img:
                        # 获取EXIF信息
                        exif = img._getexif()
                        if exif:
                            # 映射常见EXIF标签到可读名称
                            exif_tags = {
                                36867: '拍摄时间',  # DateTimeOriginal
                                271: '相机制造商',  # Make
                                272: '相机型号',  # Model
                                37387: '曝光时间',  # ExposureTime
                                37383: '光圈值',  # FNumber
                                33434: '感光度',  # ISOSpeedRatings
                                37385: '焦距',  # FocalLength
                                306: '修改时间',  # DateTime
                                282: 'X分辨率',  # XResolution
                                283: 'Y分辨率',  # YResolution
                                296: '分辨率单位',  # ResolutionUnit
                                256: '图片宽度',  # ImageWidth
                                257: '图片高度',  # ImageLength
                            }
                            for tag, value in exif.items():
                                if tag in exif_tags:
                                    # 格式化数值类型的EXIF数据
                                    if isinstance(value, tuple):
                                        # 处理分数形式的数据（如曝光时间）
                                        if len(value) == 2 and value[1] != 0:
                                            exif_data[exif_tags[tag]] = f"{value[0]}/{value[1]}"
                                        else:
                                            exif_data[exif_tags[tag]] = str(value)
                                    else:
                                        exif_data[exif_tags[tag]] = str(value)
                except Exception as e:
                    # 提取EXIF信息失败时，忽略并继续
                    pass
                
                # 替换命名规则中的变量
                new_name = rename_rule
                new_name = new_name.replace("{序号}", str(idx+1))
                new_name = new_name.replace("{原始名称}", name)
                new_name = new_name.replace("{处理后名称}", processed_name)
                new_name = new_name.replace("{扩展名}", ext)
                
                # 替换EXIF元数据变量
                for exif_key, exif_value in exif_data.items():
                    new_name = new_name.replace(f"{{{exif_key}}}", exif_value)
                
                # 生成最终文件名
                new_filename = f"{new_name}.{ext}"
                new_path = os.path.join(image_dir, new_filename)
                
                # 保存重命名历史记录
                self._rename_history.append({
                    'old_name': filename,
                    'new_name': new_filename
                })
                
                # 重命名文件
                os.rename(old_path, new_path)
                
                stats['renamed_files'] += 1
            
            return True, "图片批量重命名完成", stats
            
        except Exception as e:
            return False, f"重命名时发生异常：{str(e)}", stats
