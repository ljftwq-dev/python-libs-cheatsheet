# -*- coding: utf-8 -*-
"""pytest 配置：让测试能直接 import 仓库根目录下的 build_html 和 data_* 模块（不管从哪个目录启动）。"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
