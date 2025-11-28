import tkinter as tk
from tkinter import ttk

class LogComponent:
    """日志组件"""
    
    def __init__(self, parent, height=15):
        """
        初始化日志组件
        
        Args:
            parent: 父容器
            height: 日志文本框高度
        """
        self.parent = parent
        self.height = height
        self._create_widgets()
    
    def _create_widgets(self):
        """创建日志组件的UI元素"""
        # 创建日志文本框
        self.log_text = tk.Text(self.parent, height=self.height, wrap=tk.WORD)
        self.log_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        # 添加滚动条
        scrollbar = ttk.Scrollbar(self.parent, orient=tk.VERTICAL, command=self.log_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar.set)
        
        # 禁用文本框编辑
        self.log_text.config(state=tk.DISABLED)
    
    def log(self, message):
        """
        添加日志信息
        
        Args:
            message: 日志消息
        """
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, message + "\n")
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.parent.update_idletasks()
    
    def clear(self):
        """清空日志"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.parent.update_idletasks()
