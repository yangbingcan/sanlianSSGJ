import tkinter as tk
from tkinter import ttk

class ProgressComponent:
    """进度条组件"""
    
    def __init__(self, parent, label_text="准备就绪"):
        """
        初始化进度条组件
        
        Args:
            parent: 父容器
            label_text: 初始进度标签文本
        """
        self.parent = parent
        self._create_widgets(label_text)
    
    def _create_widgets(self, label_text):
        """创建进度条组件的UI元素"""
        # 进度条变量
        self.progress_var = tk.DoubleVar()
        
        # 进度条
        self.progress_bar = ttk.Progressbar(self.parent, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(fill=tk.X, pady=5)
        
        # 进度标签
        self.progress_label = ttk.Label(self.parent, text=label_text)
        self.progress_label.pack(pady=5)
    
    def update_progress(self, value, message):
        """
        更新进度条和进度信息
        
        Args:
            value: 进度值（0-100）
            message: 进度消息
        """
        self.progress_var.set(value)
        self.progress_label.config(text=message)
        self.parent.update_idletasks()
    
    def reset(self, label_text="准备就绪"):
        """
        重置进度条
        
        Args:
            label_text: 重置后的进度标签文本
        """
        self.progress_var.set(0)
        self.progress_label.config(text=label_text)
        self.parent.update_idletasks()
