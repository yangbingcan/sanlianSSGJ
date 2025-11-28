import tkinter as tk
from tkinter import ttk
import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from gui.tabs import ExcelImageExtractorTab

class ExcelImageExtractorGUI:
    """三联实施工具主应用程序"""
    
    def __init__(self, root):
        """
        初始化主应用程序
        
        Args:
            root: 根窗口
        """
        self.root = root
        self.root.title("三联实施工具")
        self.root.geometry("700x600")
        self.root.resizable(True, True)
        
        # 创建主框架
        main_frame = ttk.Frame(self.root, padding="0")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 创建内容区域（标签页）
        self.create_content_frame(main_frame)
    
    def create_content_frame(self, parent):
        """创建内容区域（标签页）"""
        # 直接在主框架中创建内容标签页，移除外部边距
        self.content_notebook = ttk.Notebook(parent)
        self.content_notebook.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        
        # 配置标签页
        self.setup_tabs()
    
    def setup_tabs(self):
        """配置标签页"""
        # 标签页配置
        tabs_config = [
            {
                "name": "EXCEL图片提取",
                "tab_class": ExcelImageExtractorTab
            }
        ]
        
        # 创建所有标签页
        for tab_config in tabs_config:
            # 创建标签页
            tab = ttk.Frame(self.content_notebook)
            self.content_notebook.add(tab, text=tab_config["name"])
            
            # 初始化标签页内容
            tab_config["tab_class"](tab)

def main():
    """主函数"""
    root = tk.Tk()
    app = ExcelImageExtractorGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()
