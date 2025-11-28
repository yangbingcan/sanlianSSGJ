#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
三联实施工具启动器
提供多种启动选项，方便用户选择不同的GUI界面
"""

import os
import sys
import subprocess
import tkinter as tk
from tkinter import messagebox, ttk

class AppLauncher:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("三联实施工具启动器")
        self.root.geometry("500x400")
        self.root.resizable(False, False)
        
        # 设置窗口居中
        self.center_window()
        
        # 创建界面
        self.create_widgets()
    
    def center_window(self):
        """将窗口居中显示"""
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
    
    def create_widgets(self):
        """创建界面组件"""
        # 标题
        title_frame = tk.Frame(self.root, bg="#f0f0f0", height=60)
        title_frame.pack(fill=tk.X, padx=10, pady=10)
        
        title_label = tk.Label(
            title_frame,
            text="三联实施工具",
            font=("微软雅黑", 16, "bold"),
            bg="#f0f0f0"
        )
        title_label.pack(pady=15)
        
        # 说明文本
        info_frame = tk.Frame(self.root)
        info_frame.pack(fill=tk.X, padx=20, pady=5)
        
        info_text = """三联实施工具

用于从Excel文件中提取图片，并按商品行分配图片。支持自定义命名规则、分类提取和生成映射关系文件。"""
        
        info_label = tk.Label(
            info_frame,
            text=info_text,
            justify=tk.LEFT,
            font=("微软雅黑", 10)
        )
        info_label.pack(anchor=tk.W)
        
        # 按钮框架
        button_frame = tk.Frame(self.root)
        button_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # 统一版GUI按钮
        full_btn = tk.Button(
            button_frame,
            text="三联实施工具",
            font=("微软雅黑", 14),
            bg="#4CAF50",
            fg="white",
            width=25,
            height=3,
            command=self.launch_unified_gui
        )
        full_btn.pack(pady=20)
        
        # 退出按钮
        exit_btn = tk.Button(
            button_frame,
            text="退出",
            font=("微软雅黑", 10),
            bg="#F44336",
            fg="white",
            width=10,
            command=self.root.quit
        )
        exit_btn.pack(side=tk.RIGHT, pady=10)
    
    def launch_unified_gui(self):
        """启动统一版GUI"""
        self.launch_script("gui_app.py", "Excel图片提取工具")
    
    def launch_script(self, script_name, gui_name):
        """启动指定的Python脚本"""
        script_path = os.path.join(os.getcwd(), script_name)
        
        if not os.path.exists(script_path):
            messagebox.showerror("错误", f"找不到脚本文件: {script_name}")
            return
        
        try:
            # 使用subprocess.Popen在新窗口中启动脚本
            subprocess.Popen([sys.executable, script_path])
            messagebox.showinfo("成功", f"{gui_name}已启动")
        except Exception as e:
            messagebox.showerror("错误", f"启动{gui_name}失败: {str(e)}")
    
    def run(self):
        """运行启动器"""
        self.root.mainloop()

if __name__ == "__main__":
    launcher = AppLauncher()
    launcher.run()