import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from core import ImageConverter
from gui.components import LogComponent, ProgressComponent

class ImageConverterTab:
    """图片格式转换压缩标签页"""
    
    def __init__(self, parent):
        """
        初始化图片格式转换压缩标签页
        
        Args:
            parent: 父容器
        """
        self.parent = parent
        self._is_converting = False
        self._converter = None
        self._create_widgets()
    
    def _create_widgets(self):
        """创建标签页的UI元素"""
        # 创建说明文字
        desc_label = ttk.Label(self.parent, text="用于批量转换图片格式并进行压缩")
        desc_label.pack(pady=10)
        
        # 创建文件选择区域
        file_frame = ttk.LabelFrame(self.parent, text="文件选择", padding="10")
        file_frame.pack(fill=tk.X, pady=10)
        
        # 图片目录选择
        ttk.Label(file_frame, text="图片目录：").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.image_convert_dir = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.image_convert_dir, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_image_convert_dir).grid(row=0, column=2, padx=5, pady=5)
        
        # 输出目录选择
        ttk.Label(file_frame, text="输出目录：").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.image_convert_output_dir = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.image_convert_output_dir, width=50).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_image_convert_output_dir).grid(row=1, column=2, padx=5, pady=5)
        
        # 创建转换选项区域
        option_frame = ttk.LabelFrame(self.parent, text="转换选项", padding="10")
        option_frame.pack(fill=tk.X, pady=10)
        
        # 目标格式选择
        ttk.Label(option_frame, text="目标格式：").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.target_format = tk.StringVar(value="jpg")
        format_combo = ttk.Combobox(option_frame, textvariable=self.target_format, values=["jpg", "png", "webp"], width=10)
        format_combo.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        format_combo.current(0)
        
        # 压缩质量选择
        ttk.Label(option_frame, text="压缩质量：").grid(row=1, column=0, sticky=tk.W, pady=5)
        quality_frame = ttk.Frame(option_frame)
        quality_frame.grid(row=1, column=1, padx=5, pady=5, sticky=tk.W)
        
        self.compress_quality = tk.IntVar(value=80)
        quality_slider = ttk.Scale(quality_frame, from_=0, to=100, orient=tk.HORIZONTAL, variable=self.compress_quality, length=200)
        quality_slider.pack(side=tk.LEFT, padx=5)
        quality_label = ttk.Label(quality_frame, textvariable=self.compress_quality, width=5)
        quality_label.pack(side=tk.LEFT, padx=5)
        
        # 创建按钮区域
        button_frame = ttk.Frame(self.parent)
        button_frame.pack(pady=15)
        
        self.start_button = ttk.Button(button_frame, text="开始处理", command=self.start_convert_compress, width=15)
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        self.cancel_button = ttk.Button(button_frame, text="取消", command=self.cancel_convert_compress, width=15, state=tk.DISABLED)
        self.cancel_button.pack(side=tk.LEFT, padx=10)
        
        # 创建进度区域
        progress_frame = ttk.LabelFrame(self.parent, text="处理进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=10)
        
        # 进度组件
        self.progress = ProgressComponent(progress_frame)
        
        # 创建日志区域
        log_frame = ttk.LabelFrame(self.parent, text="处理日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 日志组件
        self.log = LogComponent(log_frame)
    
    def browse_image_convert_dir(self):
        """浏览选择图片转换目录"""
        dir_path = filedialog.askdirectory(title="选择图片目录")
        if dir_path:
            self.image_convert_dir.set(dir_path)
    
    def browse_image_convert_output_dir(self):
        """浏览选择图片转换输出目录"""
        dir_path = filedialog.askdirectory(title="选择输出目录")
        if dir_path:
            self.image_convert_output_dir.set(dir_path)
    
    def start_convert_compress(self):
        """开始批量转换和压缩"""
        # 验证输入
        image_dir = self.image_convert_dir.get().strip()
        output_dir = self.image_convert_output_dir.get().strip()
        target_format = self.target_format.get().strip()
        
        if not image_dir:
            messagebox.showerror("错误", "请选择图片目录")
            return
        
        if not output_dir:
            messagebox.showerror("错误", "请选择输出目录")
            return
        
        # 禁用开始按钮，启用取消按钮
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self._is_converting = True
        
        # 清空日志和进度
        self.log.clear()
        self.progress.reset("准备开始处理")
        
        # 创建转换器实例
        self._converter = ImageConverter()
        
        # 在新线程中执行转换任务，避免阻塞GUI
        threading.Thread(
            target=self.batch_convert_compress,
            args=(image_dir, output_dir, target_format, self.compress_quality.get()),
            daemon=True
        ).start()
    
    def cancel_convert_compress(self):
        """取消转换任务"""
        self._is_converting = False
        if self._converter:
            self._converter.cancel()
        self.log.log("用户取消了转换任务")
        self.progress.reset("转换已取消")
        self.start_button.config(state=tk.NORMAL)
        self.cancel_button.config(state=tk.DISABLED)
    
    def batch_convert_compress(self, image_dir, output_dir, target_format, quality):
        """批量转换图片格式并压缩"""
        try:
            self.log.log("=== 开始图片格式转换压缩 ===")
            self.log.log(f"图片目录：{image_dir}")
            self.log.log(f"输出目录：{output_dir}")
            self.log.log(f"目标格式：{target_format}")
            self.log.log(f"压缩质量：{quality}")
            
            # 更新进度
            self.progress.update_progress(10, "获取图片文件列表...")
            self.log.log("\n1. 获取图片文件列表...")
            
            # 调用核心转换功能
            success, message, stats = self._converter.batch_convert_compress(
                image_dir, output_dir, target_format, quality
            )
            
            if success:
                # 更新进度
                self.progress.update_progress(100, "处理完成")
                self.log.log("\n=== 图片格式转换压缩完成 ===")
                self.log.log(f"   共处理 {stats['converted_files']} 个图片文件")
                self.log.log(f"   图片保存目录：{output_dir}")
                
                messagebox.showinfo("成功", "图片格式转换压缩完成！")
            else:
                # 更新进度
                self.progress.update_progress(0, "处理失败")
                self.log.log(f"\n错误：{message}")
                messagebox.showerror("错误", message)
                
        except Exception as e:
            self.log.log(f"\n错误：处理时发生异常 - {str(e)}")
            import traceback
            self.log.log(traceback.format_exc())
            messagebox.showerror("错误", f"处理时发生异常：{str(e)}")
        finally:
            # 恢复按钮状态
            self.start_button.config(state=tk.NORMAL)
            self.cancel_button.config(state=tk.DISABLED)
            self._is_converting = False
