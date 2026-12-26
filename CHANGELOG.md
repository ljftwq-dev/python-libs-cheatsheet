# 更新日志

只记对使用者和贡献者可见的变化。仓库不打版本号，没发布的改动都放在 Unreleased 下面。

## [Unreleased]

### 新增

- `LICENSE`：MIT 许可证全文。README 原先只写了一句 "MIT"，仓库里其实没有许可证文件。
- 搜索支持空格隔开多个词（`rolling std`），每个词都出现才命中，命中的词全部高亮。
- 搜索后按 `Enter` / `↓` 跳到下一条结果，`Shift+Enter` / `↑` 上一条（像浏览器的查找条）：当前卡片描边、滚到视野中间，统计栏显示"第 n / N 个"。
- 每张卡片有稳定的锚点 id，从函数名来（`numpy-linalg-solve`、`numpy-基础切片`），插一条新词条不会让别的链接失效；点函数名复制带锚点的链接，用带锚点的网址打开会定位并高亮那张卡片。
- 深色模式第一次打开跟着系统设置，页面渲染前就定好主题；手动切换后记住你的选择。
- 打印 / 存 PDF 样式（`Ctrl+P`）：只印词条，浅色两栏，卡片不会被拆到两页，带页边距。
- `tests/test_cheatsheet.py`：只依赖标准库和 pytest，不用装四个库。检查词条数据完整、示例代码语法合法、生成的 HTML 里词条一条不少且不引用外部资源、README 表格数字和 `data_*.py` 一致、主题和打印样式的结构。
- `tests/js/page.test.mjs`：页面脚本里不碰 DOM 的函数（搜索分词、高亮切分、主题判定）用 Node 自带的测试跑，不需要 npm。
- `tests/test_examples_run.py`（可选）：设 `CHEATSHEET_RUN_EXAMPLES=1` 后，把不依赖上下文变量的示例原样执行一遍；需要本机装四个库。
- GitHub Actions CI（`.github/workflows/ci.yml`）：在 Python 3.10 和 3.14 上跑 ruff 和 pytest，并核对 `cheatsheet.html` 是由当前的 `data_*.py` 生成的。
- `python build_html.py --out 路径`：把 HTML 生成到指定文件。

### 修复

- README 表格里 PyTorch 的分类数写成 14（实际是 12），合计写成 50（实际是 48）。
- 14 条词条的代码、输出或说明有错，都是把示例真的跑一遍（NumPy 2.4 / pandas 3.0 / scikit-learn 1.8 / PyTorch 2.11）或查 API 现状发现的：
  - `np.concatenate` / `np.stack` / `np.vstack` / `np.hstack` 的示例参数写错了，直接报 TypeError；改成同一个输入 `[1, 2]`、`[3, 4]`，四种拼接的差别一眼能看出来。
  - `np.divmod(7, 3)` 的输出写成 `(3, 1)`，实际是 `(2, 1)`。
  - `np.lexsort([[1,0],[0,1]])` 的输出写成 `array([1, 0])`，实际是 `array([0, 1])`（最后一项是主键，说明本来就是对的）。
  - `np.array([1]).dtype` 的输出 `dtype('int32')` 只在旧版 NumPy 的 Windows 上成立，改成 `dtype('int64')`。
  - `np.linalg.solve` 的示例里混进了中文说明；`model.train / eval` 的示例在分号后面接了 `with` 语句；`nn.Sequential` 的示例是个 `...` 占位。三条都换成能跑的写法。
  - `df.first / last`：这两个方法在 pandas 3.0 已经移除，词条改成 `df.loc[start:end]` 并注明。
  - `df.applymap` 同样在 pandas 3.0 移除，说明里补上。
  - `mean_squared_error` 的说明写成"sklearn 版是负的"，不对：返回值非负，取负号的是交叉验证的评分名 `neg_mean_squared_error`。
  - 词条名 `df duplicated` 少了个点。
- 搜索高亮在转义后的 HTML 上做替换，说明里的 `&` 会显示成字面的 `&amp;`；现在按纯文本重建节点。
- 搜索框里输入的文字被直接拼进 `innerHTML`；现在按纯文本插入。
- 宽度窄于约 520px 的窗口（大屏手机横过来、分屏小窗都算）整页横向滚动，主要是顶栏副标题不许换行，其次是卡片列宽写死 395px；两处都改了，实测 360–600px 宽都不再溢出。
- 用 Tab 键走到"复制"按钮时按钮是透明的（只在鼠标悬停时出现）；现在键盘聚焦时也显示。
- `python build_html.py` 从别的目录启动时会把文件写到当前目录；现在固定写到脚本同目录的 `cheatsheet.html`。

### 变更

- 页眉上的日期从模板里写死的 `2026-09` 提成 `build_html.py` 顶部的 `DATA_UPDATED`，并更新为 `2026-12`（内容最后一次更新的月份）。
- 构建结束时在终端打印每个库的分类数和词条数，README 表格的数字以它为准。
- README 补上"生成 / 重建 HTML"三步、测试、参与贡献三节，并说明数字来源、示例不是每条都能单独运行。
- `.gitignore` 补上 pytest / ruff / mypy 缓存和虚拟环境目录；`.gitattributes` 统一行尾（进仓库的文本一律 LF）。
