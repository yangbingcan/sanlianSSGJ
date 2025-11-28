import os

class ImageConverter:
    """图片格式转换压缩核心类"""
    
    def __init__(self):
        self._is_cancelled = False
    
    def cancel(self):
        """取消当前操作"""
        self._is_cancelled = True
    
    def is_cancelled(self):
        """检查是否已取消"""
        return self._is_cancelled
    
    def preview_quality(self, image_path, output_dir, target_format, quality_range=None):
        """
        生成不同质量的预览图，用于选择合适的压缩质量
        
        Args:
            image_path (str): 单个图片文件路径
            output_dir (str): 预览图输出目录
            target_format (str): 目标格式（jpg, png, webp）
            quality_range (list, optional): 质量范围列表，默认[20, 40, 60, 80, 100]
            
        Returns:
            tuple: (success, message, preview_files)
        """
        preview_files = []
        
        # 检查文件是否存在
        if not os.path.exists(image_path):
            return False, f"错误：图片文件 '{image_path}' 不存在", preview_files
        
        # 检查输出目录，如果不存在则创建
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        # 默认质量范围
        if quality_range is None:
            quality_range = [20, 40, 60, 80, 100]
        
        try:
            from PIL import Image
        except ImportError:
            return False, "错误：缺少PIL库，请安装Pillow", preview_files
        
        try:
            # 打开图片
            img = Image.open(image_path)
            
            # 如果是PNG格式，转换为RGB模式
            if target_format.lower() == 'jpg' and img.mode == 'RGBA':
                img = img.convert('RGB')
            
            # 生成不同质量的预览图
            for quality in quality_range:
                if self.is_cancelled():
                    return False, "操作已取消", preview_files
                
                # 生成预览文件名
                filename = os.path.basename(image_path)
                name, ext = os.path.splitext(filename)
                preview_filename = f"{name}_preview_q{quality}.{target_format}"
                preview_path = os.path.join(output_dir, preview_filename)
                
                # 保存预览图
                img.save(preview_path, format=target_format.upper(), quality=quality)
                preview_files.append(preview_filename)
            
            return True, f"成功生成 {len(preview_files)} 个质量预览图", preview_files
        except Exception as e:
            return False, f"生成预览图时出错：{str(e)}", preview_files
    
    def batch_convert_compress(self, image_dir, output_dir, target_format, quality, resize_width=None, resize_height=None, resize_percent=None, watermark_text=None, watermark_image=None, watermark_position='bottom_right', watermark_opacity=0.5, crop_left=None, crop_top=None, crop_right=None, crop_bottom=None, crop_width=None, crop_height=None, crop_position='center', rotate_angle=0):
        """
        批量转换图片格式并压缩
        
        Args:
            image_dir (str): 图片目录路径
            output_dir (str): 输出目录路径
            target_format (str): 目标格式（jpg, png, webp）
            quality (int): 压缩质量（0-100）
            resize_width (int, optional): 调整后的宽度，与resize_height配合使用
            resize_height (int, optional): 调整后的高度，与resize_width配合使用
            resize_percent (int, optional): 调整百分比，0-100
            watermark_text (str, optional): 文字水印内容
            watermark_image (str, optional): 图片水印路径
            watermark_position (str, optional): 水印位置，可选值：top_left, top_right, bottom_left, bottom_right, center
            watermark_opacity (float, optional): 水印透明度，0-1
            crop_left (int, optional): 裁剪左边距
            crop_top (int, optional): 裁剪上边距
            crop_right (int, optional): 裁剪右边距
            crop_bottom (int, optional): 裁剪下边距
            crop_width (int, optional): 裁剪宽度，与crop_height配合使用
            crop_height (int, optional): 裁剪高度，与crop_width配合使用
            crop_position (str, optional): 裁剪位置，可选值：top_left, top_right, bottom_left, bottom_right, center
            rotate_angle (float, optional): 旋转角度，0-360度
            
        Returns:
            tuple: (success, message, stats)
        """
        stats = {
            'total_files': 0,
            'converted_files': 0
        }
        
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return False, "错误：缺少PIL库，请安装Pillow", stats
        
        try:
            # 检查目录是否存在
            if not os.path.exists(image_dir):
                return False, f"错误：图片目录 '{image_dir}' 不存在", stats
            
            # 检查输出目录，如果不存在则创建
            if not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            # 获取所有图片文件，支持更多格式
            image_files = []
            for filename in os.listdir(image_dir):
                if self.is_cancelled():
                    return False, "操作已取消", stats
                
                file_path = os.path.join(image_dir, filename)
                if os.path.isfile(file_path) and filename.lower().endswith((
                    '.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp',
                    '.svg', '.heic', '.heif', '.tiff', '.tif', '.psd', '.raw'
                )):
                    image_files.append(filename)
            
            stats['total_files'] = len(image_files)
            
            # 开始转换和压缩
            for idx, filename in enumerate(image_files):
                if self.is_cancelled():
                    return False, "操作已取消", stats
                
                # 处理图片
                old_path = os.path.join(image_dir, filename)
                name, ext = os.path.splitext(filename)
                ext = ext.lower()
                
                # 生成新文件名
                new_filename = f"{name}.{target_format}"
                new_path = os.path.join(output_dir, new_filename)
                
                try:
                    # 处理HEIC/HEIF格式
                    if ext in ['.heic', '.heif']:
                        try:
                            import pyheif
                            # 使用pyheif库打开HEIC文件
                            heif_file = pyheif.read(old_path)
                            # 转换为PIL Image对象
                            img = Image.frombytes(
                                heif_file.mode,
                                heif_file.size,
                                heif_file.data,
                                "raw",
                                heif_file.mode,
                                heif_file.stride,
                            )
                        except ImportError:
                            return False, "错误：处理HEIC/HEIF格式需要安装pyheif库", stats
                        except Exception as e:
                            # 记录错误但继续处理其他文件
                            continue
                    # 处理SVG格式
                    elif ext == '.svg':
                        try:
                            from svglib.svglib import svg2rlg
                            from reportlab.graphics import renderPM
                            # 使用svglib库打开SVG文件
                            drawing = svg2rlg(old_path)
                            # 转换为PNG格式
                            renderPM.drawToFile(drawing, new_path, fmt=target_format.upper(), dpi=300)
                            # 跳过后续处理
                            stats['converted_files'] += 1
                            continue
                        except ImportError:
                            return False, "错误：处理SVG格式需要安装svglib和reportlab库", stats
                        except Exception as e:
                            # 记录错误但继续处理其他文件
                            continue
                    # 处理其他格式
                    else:
                        # 打开并处理图片
                        img = Image.open(old_path)
                    
                    # 如果是PNG格式，转换为RGB模式
                    if target_format.lower() == 'jpg' and img.mode == 'RGBA':
                        img = img.convert('RGB')
                    
                    # 裁剪图片
                    width, height = img.size
                    crop_box = (0, 0, width, height)  # 默认不裁剪
                    
                    # 基于边距的裁剪
                    if crop_left is not None or crop_top is not None or crop_right is not None or crop_bottom is not None:
                        left = crop_left if crop_left is not None else 0
                        top = crop_top if crop_top is not None else 0
                        right = width - (crop_right if crop_right is not None else 0)
                        bottom = height - (crop_bottom if crop_bottom is not None else 0)
                        crop_box = (left, top, right, bottom)
                    # 基于固定尺寸的裁剪
                    elif crop_width is not None and crop_height is not None:
                        # 计算裁剪位置
                        crop_w = min(crop_width, width)
                        crop_h = min(crop_height, height)
                        
                        if crop_position == 'top_left':
                            left = 0
                            top = 0
                        elif crop_position == 'top_right':
                            left = width - crop_w
                            top = 0
                        elif crop_position == 'bottom_left':
                            left = 0
                            top = height - crop_h
                        elif crop_position == 'bottom_right':
                            left = width - crop_w
                            top = height - crop_h
                        else:  # center
                            left = (width - crop_w) // 2
                            top = (height - crop_h) // 2
                        
                        crop_box = (left, top, left + crop_w, top + crop_h)
                    
                    # 执行裁剪
                    if crop_box != (0, 0, width, height):
                        img = img.crop(crop_box)
                    
                    # 旋转图片
                    if rotate_angle != 0:
                        # 使用expand=True确保旋转后图片完整显示
                        img = img.rotate(rotate_angle, expand=True, resample=Image.Resampling.LANCZOS)
                    
                    # 调整图片尺寸
                    if resize_percent is not None and 0 < resize_percent <= 100:
                        # 按百分比调整
                        width, height = img.size
                        new_width = int(width * resize_percent / 100)
                        new_height = int(height * resize_percent / 100)
                        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    elif resize_width is not None or resize_height is not None:
                        # 按固定尺寸调整
                        width, height = img.size
                        new_width = resize_width if resize_width is not None else width
                        new_height = resize_height if resize_height is not None else height
                        
                        # 如果只指定了一个维度，保持比例
                        if resize_width is None:
                            new_width = int(width * new_height / height)
                        elif resize_height is None:
                            new_height = int(height * new_width / width)
                        
                        img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)
                    
                    # 添加水印
                    if watermark_text or watermark_image:
                        # 创建水印图层
                        watermark_layer = Image.new('RGBA', img.size, (255, 255, 255, 0))
                        draw = ImageDraw.Draw(watermark_layer)
                        
                        if watermark_text:
                            # 添加文字水印
                            try:
                                from PIL import ImageFont
                                # 使用默认字体，大小为图片高度的5%
                                font_size = max(12, int(img.height * 0.05))
                                # 尝试使用系统字体
                                try:
                                    font = ImageFont.truetype("arial.ttf", font_size)
                                except:
                                    # 如果找不到arial字体，使用默认字体
                                    font = ImageFont.load_default()
                                
                                # 计算文字大小
                                text_bbox = draw.textbbox((0, 0), watermark_text, font=font)
                                text_width = text_bbox[2] - text_bbox[0]
                                text_height = text_bbox[3] - text_bbox[1]
                                
                                # 计算文字位置
                                margin = int(img.height * 0.02)
                                if watermark_position == 'top_left':
                                    x = margin
                                    y = margin
                                elif watermark_position == 'top_right':
                                    x = img.width - text_width - margin
                                    y = margin
                                elif watermark_position == 'bottom_left':
                                    x = margin
                                    y = img.height - text_height - margin
                                elif watermark_position == 'bottom_right':
                                    x = img.width - text_width - margin
                                    y = img.height - text_height - margin
                                else:  # center
                                    x = (img.width - text_width) // 2
                                    y = (img.height - text_height) // 2
                                
                                # 绘制文字水印
                                draw.text((x, y), watermark_text, font=font, fill=(255, 255, 255, int(255 * watermark_opacity)))
                            except Exception as e:
                                # 文字水印处理失败，继续处理图片
                                pass
                        
                        if watermark_image:
                            # 添加图片水印
                            try:
                                # 打开水印图片
                                watermark_img = Image.open(watermark_image).convert('RGBA')
                                
                                # 调整水印图片大小，最大为原图的20%
                                max_watermark_size = max(50, int(min(img.width, img.height) * 0.2))
                                watermark_width, watermark_height = watermark_img.size
                                ratio = min(max_watermark_size / watermark_width, max_watermark_size / watermark_height)
                                new_watermark_width = int(watermark_width * ratio)
                                new_watermark_height = int(watermark_height * ratio)
                                watermark_img = watermark_img.resize((new_watermark_width, new_watermark_height), Image.Resampling.LANCZOS)
                                
                                # 调整水印透明度
                                watermark_data = watermark_img.getdata()
                                new_watermark_data = []
                                for item in watermark_data:
                                    if item[3] > 0:  # 如果是透明通道
                                        new_watermark_data.append((item[0], item[1], item[2], int(item[3] * watermark_opacity)))
                                    else:
                                        new_watermark_data.append(item)
                                watermark_img.putdata(new_watermark_data)
                                
                                # 计算水印位置
                                margin = int(img.height * 0.02)
                                if watermark_position == 'top_left':
                                    x = margin
                                    y = margin
                                elif watermark_position == 'top_right':
                                    x = img.width - new_watermark_width - margin
                                    y = margin
                                elif watermark_position == 'bottom_left':
                                    x = margin
                                    y = img.height - new_watermark_height - margin
                                elif watermark_position == 'bottom_right':
                                    x = img.width - new_watermark_width - margin
                                    y = img.height - new_watermark_height - margin
                                else:  # center
                                    x = (img.width - new_watermark_width) // 2
                                    y = (img.height - new_watermark_height) // 2
                                
                                # 粘贴水印图片
                                watermark_layer.paste(watermark_img, (x, y), watermark_img)
                            except Exception as e:
                                # 图片水印处理失败，继续处理图片
                                pass
                        
                        # 将水印图层合并到原图
                        if img.mode != 'RGBA':
                            img = img.convert('RGBA')
                        img = Image.alpha_composite(img, watermark_layer)
                        # 如果目标格式是JPG，转换回RGB模式
                        if target_format.lower() == 'jpg':
                            img = img.convert('RGB')
                    
                    # 保存图片，设置质量
                    img.save(new_path, format=target_format.upper(), quality=quality)
                    img.close()
                except Exception as e:
                    # 记录错误但继续处理其他文件
                    continue
                
                stats['converted_files'] += 1
            
            return True, "图片格式转换压缩完成", stats
            
        except Exception as e:
            return False, f"处理时发生异常：{str(e)}", stats
