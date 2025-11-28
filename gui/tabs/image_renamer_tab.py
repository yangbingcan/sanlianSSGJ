import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
from core import ImageRenamer
from gui.components import LogComponent, ProgressComponent

class ImageRenamerTab:
    """图片批量重命名标签页"""
    
    def __init__(self, parent):
        """
        初始化图片批量重命名标签页
        
        Args:
            parent: 父容器
        """
        self.parent = parent
        self._is_renaming = False
        self._renamer = None
        self._create_widgets()
    
    def _create_widgets(self):
        """创建标签页的UI元素"""
        # 创建说明文字
        desc_label = ttk.Label(self.parent, text="用于批量重命名图片文件")
        desc_label.pack(pady=10)
        
        # 创建文件选择区域
        file_frame = ttk.LabelFrame(self.parent, text="文件选择", padding="10")
        file_frame.pack(fill=tk.X, pady=10)
        
        # 图片目录选择
        ttk.Label(file_frame, text="图片目录：").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.image_dir = tk.StringVar()
        ttk.Entry(file_frame, textvariable=self.image_dir, width=50).grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(file_frame, text="浏览", command=self.browse_image_dir).grid(row=0, column=2, padx=5, pady=5)
        
        # 重命名规则
        ttk.Label(file_frame, text="重命名规则：").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.rename_rule = tk.StringVar(value="{序号}_{原始名称}")
        ttk.Entry(file_frame, textvariable=self.rename_rule, width=50).grid(row=1, column=1, padx=5, pady=5)
        ttk.Label(file_frame, text="支持变量：{序号}, {原始名称}, {扩展名}", font=('Arial', 8)).grid(row=2, column=1, sticky=tk.W, padx=5)
        
        # 创建按钮区域
        button_frame = ttk.Frame(self.parent)
        button_frame.pack(pady=15)
        
        self.start_button = ttk.Button(button_frame, text="开始重命名", command=self.start_rename, width=15)
        self.start_button.pack(side=tk.LEFT, padx=10)
        
        self.cancel_button = ttk.Button(button_frame, text="取消", command=self.cancel_rename, width=15, state=tk.DISABLED)
        self.cancel_button.pack(side=tk.LEFT, padx=10)
        
        # 创建进度区域
        progress_frame = ttk.LabelFrame(self.parent, text="重命名进度", padding="10")
        progress_frame.pack(fill=tk.X, pady=10)
        
        # 进度组件
        self.progress = ProgressComponent(progress_frame)
        
        # 创建日志区域
        log_frame = ttk.LabelFrame(self.parent, text="重命名日志", padding="10")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)
        
        # 日志组件
        self.log = LogComponent(log_frame)
    
    def browse_image_dir(self):
        """浏览选择图片目录"""
        dir_path = filedialog.askdirectory(title="选择图片目录")
        if dir_path:
            self.image_dir.set(dir_path)
    
    def start_rename(self):
        """开始批量重命名"""
        # 验证输入
        image_dir = self.image_dir.get().strip()
        rename_rule = self.rename_rule.get().strip()
        
        if not image_dir:
            messagebox.showerror("错误", "请选择图片目录")
            return
        
        if not rename_rule:
            messagebox.showerror("错误", "请输入重命名规则")
            return
        
        # 禁用开始按钮，启用取消按钮
        self.start_button.config(state=tk.DISABLED)
        self.cancel_button.config(state=tk.NORMAL)
        self._is_renaming = True
        
        # 清空日志和进度
        self.log.clear()
        self.progress.reset("准备开始重命名")
        
        # 创建重命名器实例
        self._renamer = ImageRenamer()
        
        # 在新线程中执行重命名任务，避免阻塞GUI
        threading.Thread(
            target=self.batch_rename,
            args=(image_dir, rename_rule),
            daemon=True
        ).start()
    
    def cancel_rename(self):
        """取消重命名任务"""
        self._is_renaming = False
        if self._renamer:
            self._renamer.cancel()
        self.log.log("用户取消了重命名任务")
        self.progress.reset("重命名已取消")
        self.start_button.config(state=tk.NORMAL)
        self.cancel_button.config(state=tk.DISABLED)
    
    def batch_rename(self, image_dir, rename_rule):
        """批量重命名图片文件"""
        try:
            self.log.log("=== 开始图片批量重命名 ===")
            self.log.log(f"图片目录：{image_dir}")
            self.log.log(f"重命名规则：{rename_rule}")
            
            # 更新进度
            self.progress.update_progress(10, "获取图片文件列表...")
            self.log.log("\n1. 获取图片文件列表...")
            
            # 调用核心重命名功能
            success, message, stats = self._renamer.batch_rename(image_dir, rename_rule)
            
            if success:
                # 更新进度
                self.progress.update_progress(100, "重命名完成")
                self.log.log("\n=== 图片批量重命名完成 ===")
                self.log.log(f"   共重命名 {stats['renamed_files']} 个图片文件")
                self.log.log(f"   图片保存目录：{image_dir}")
                
                messagebox.showinfo("成功", "图片批量重命名完成！")
            else:
                # 更新进度
                self.progress.update_progress(0, "重命名失败")
                self.log.log(f"\n错误：{message}")
                messagebox.showerror("错误", message)
                
        except Exception as e:
            self.log.log(f"\n错误：重命名时发生异常 - {str(e)}")
            import traceback
            self.log.log(traceback.format_exc())
            messagebox.showerror("错误", f"重命名时发生异常：{str(e)}")
        finally:
            # 恢复按钮状态
            self.start_button.config(state=tk.NORMAL)
            self.cancel_button.config(state=tk.DISABLED)
            self._is_renaming = False
