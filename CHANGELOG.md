# 更新日志

只记对使用者和贡献者可见的变化。仓库不打版本号，没发布的改动都放在 Unreleased 下面。

## [Unreleased]

### 新增

- `LICENSE`：MIT 许可证全文。README 原先只写了一句 "MIT"，仓库里其实没有许可证文件。
- `tests/test_cheatsheet.py`：只依赖标准库和 pytest，不用装四个库。检查词条数据完整、示例代码语法合法、生成的 HTML 里词条一条不少且不引用外部资源、README 表格数字和 `data_*.py` 一致。
- GitHub Actions CI（`.github/workflows/ci.yml`）：在 Python 3.10 和 3.14 上跑 ruff 和 pytest，并核对 `cheatsheet.html` 是由当前的 `data_*.py` 生成的。
- `python build_html.py --out 路径`：把 HTML 生成到指定文件。

### 修复

- README 表格里 PyTorch 的分类数写成 14（实际是 12），合计写成 50（实际是 48）。
- 两条示例代码不是合法 Python：`np.linalg.solve` 的示例里混进了中文说明，`model.train / eval` 的示例在分号后面接了 `with` 语句。
- `python build_html.py` 从别的目录启动时会把文件写到当前目录；现在固定写到脚本同目录的 `cheatsheet.html`。

### 变更

- 构建结束时在终端打印每个库的分类数和词条数，README 表格的数字以它为准。
- README 补上"生成 / 重建 HTML"三步、测试、参与贡献三节。
- `.gitignore` 补上 pytest / ruff / mypy 缓存和虚拟环境目录。
