import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from core import ExcelImageExtractor
from gui.components import LogComponent, ProgressComponent

class ExcelImageExtractorTab:
    """Excel图片提取标签页"""
    
    def __init__(self, parent):
        """
        初始化Excel图片提取标签页
        
        Args:
            parent: 父容器
        """
        self.parent = parent
        self._is_extracting = False
        self._extractor = None
        self._create_widgets()
    
    def _create_widgets(self):
        """创建标签页的UI元素"""
        # 创建说明文字
        desc_label = ttk.Label(self.parent, text="用于从Excel文件中提取图片，并按商品行分配图片")
        desc_label.pack(pady=10)
        
        # 创建文件选择区域
        file_frame = ttk.LabelFrame(self.parent, text="文件选择", padding="10")
        file_frame.pack(fill=tk.X, pady=10)
        
        # Excel文件选择
        ttk.Label(file_frame, text="Excel文件：").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.excel_path = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.excel_path, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_excel).grid(row=0, column=2, padx=5, pady=5)
        
        # 输出目录选择
        ttk.Label(file_frame, text="输出目录：").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.output_dir = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.output_dir, width=50).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_output).grid(row=1, column=2, padx=5, pady=5)
        
        # 映射文件名
        ttk.Label(file_frame, text="映射文件：").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.mapping_file = tk.StringVar(value="image_mapping.csv")
        ttk.Entry(file_frame, textvariable=self.mapping_file, width=50).grid(row=2, column=1, padx=5, pady=5)
        
        # 命名规则
        ttk.Label(file_frame, text="命名规则：").grid(row=3, column=0, sticky=tk.W, pady=5)
        self.naming_rule = tk.StringVar(value="{商品标识}_row{行号}_{序号}")
        ttk.Entry(file_frame, textvariable=self.naming_rule, width=50).grid(row=3, column=1, padx=5, pady=5)
        ttk.Label(file_frame, text="支持变量：{商品标识}, {行号}, {序号}, {扩展名}", font=('Arial', 8)).grid(row=4, column=1, sticky=tk.W, padx=5)
        
        # 创建按钮区域
        button_frame = ttk.Frame(self.parent)
        button_frame.pack(pady=15)
        
        self.start_button = ttk.Button(button_frame, text="开始提取", command=self.start_extraction, width=15)
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        self.cancel_button = ttk.Button(button_frame, text="取消", command=self.cancel_extraction, width=15, state=tk.DISABLED)
        self.cancel_button.pack(side=tk.LEFT, padx=10)
        
        # 创建进度区域
        progress_frame = ttk.LabelFrame(self.parent, text="提取进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=10)
        
        # 进度组件
        self.progress = ProgressComponent(progress_frame)
        
        # 创建日志区域
        log_frame = ttk.LabelFrame(self.parent, text="提取日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 日志组件
        self.log = LogComponent(log_frame)
    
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
        
        # 检查Excel文件格式
        if not (excel_path.endswith('.xlsx') or excel_path.endswith('.xlsm')):
            messagebox.showerror("错误", "仅支持 .xlsx 和 .xlsm 格式的Excel文件")
            return
        
        # 禁用开始按钮，启用取消按钮
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self._is_extracting = True
        
        # 清空日志和进度
        self.log.clear()
        self.progress.reset("准备开始提取")
        
        # 创建提取器实例
        self._extractor = ExcelImageExtractor()
        
        # 在新线程中执行提取任务，避免阻塞GUI
        threading.Thread(
            target=self.extract_images,
            args=(excel_path, output_dir, mapping_file, self.naming_rule.get()),
            daemon=True
        ).start()
    
    def cancel_extraction(self):
        """取消提取任务"""
        self._is_extracting = False
        if self._extractor:
            self._extractor.cancel()
        self.log.log("用户取消了提取任务")
        self.progress.reset("提取已取消")
        self.start_button.config(state=tk.NORMAL)
        self.cancel_button.config(state=tk.DISABLED)
    
    def extract_images(self, excel_path, output_dir, mapping_file, naming_rule):
        """提取Excel中的图片"""
        try:
            self.log.log("=== 开始Excel图片提取 ===")
            self.log.log(f"Excel文件：{excel_path}")
            self.log.log(f"输出目录：{output_dir}")
            self.log.log(f"映射文件：{mapping_file}")
            
            # 更新进度
            self.progress.update_progress(10, "读取Excel数据...")
            self.log.log("\n1. 读取Excel数据...")
            
            # 调用核心提取功能
            success, message, stats = self._extractor.extract_images(
                excel_path, output_dir, mapping_file, naming_rule
            )
            
            if success:
                # 更新进度
                self.progress.update_progress(100, "提取完成")
                self.log.log("\n=== Excel图片提取完成 ===")
                self.log.log(f"   共处理 {stats['total_rows']} 个商品行")
                self.log.log(f"   生成 {stats['extracted_images']} 个独立图片文件")
                self.log.log(f"   图片保存目录：{output_dir}")
                self.log.log(f"   映射关系文件：{output_dir}/{mapping_file}")
                
                messagebox.showinfo("成功", "图片提取完成！")
            else:
                # 更新进度
                self.progress.update_progress(0, "提取失败")
                self.log.log(f"\n错误：{message}")
                messagebox.showerror("错误", message)
                
        except Exception as e:
            self.log.log(f"\n错误：提取图片时发生异常 - {str(e)}")
            import traceback
            self.log.log(traceback.format_exc())
            messagebox.showerror("错误", f"提取图片时发生异常：{str(e)}")
        finally:
            # 恢复按钮状态
            self.start_button.config(state=tk.NORMAL)
            self.cancel_button.config(state=tk.DISABLED)
            self._is_extracting = False
