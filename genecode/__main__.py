#!/usr/bin/env python3
"""
GeneCode - 入口脚本
"""
import sys
import os

# 将项目根目录添加到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 导入并运行 CLI
from genecode.client.cli import main

if __name__ == "__main__":
    main()
