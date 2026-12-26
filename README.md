# python-libs-cheatsheet · 四库函数速查大全

[![CI](https://github.com/ljftwq-dev/python-libs-cheatsheet/actions/workflows/ci.yml/badge.svg)](https://github.com/ljftwq-dev/python-libs-cheatsheet/actions/workflows/ci.yml)

一个**单文件、可搜索、离线可用**的 Python 数据科学函数速查手册，覆盖四大库：

| 库 | 词条数 | 分类数 |
|---|---|---|
| NumPy | 142 | 11 |
| pandas | 127 | 13 |
| scikit-learn | 81 | 12 |
| PyTorch | 124 | 12 |
| **合计** | **474** | **48** |

数字怎么来的：`python build_html.py` 跑完会在终端打印每个库的"分类数 / 词条数"，上表照抄那一屏。`tests/test_cheatsheet.py` 里有测试比对着这张表，改了 `data_*.py` 忘了改这里，CI 会红。

一个词条不一定只对应一个函数：同族函数会合并成一条（如 `np.log / log2 / log10`、`gb.sum / mean / max...`），页面上写的"N 个函数"指的就是词条数。

每个词条包含：**函数签名 + 中文说明 + 最小示例代码 + 运行输出**，面向量化金融与数据科学场景（动量策略、回测防前视偏差、缺失值清洗、时序交叉验证、组内滚动等金融常用姿势都标了出来）。示例尽量短、能照抄，但不少示例假定你手里已经有 `df` / `X` / `model` 这类变量（看签名就知道该传什么），不是每条都能单独运行。

内容更新到什么时候：页眉上的 `2026-12` 是内容最后一次更新的月份（`build_html.py` 顶部的 `DATA_UPDATED`）。这一次把不依赖上下文变量的 168 条示例真的跑了一遍（NumPy 2.4 / pandas 3.0 / scikit-learn 1.8 / PyTorch 2.11），加上逐条语法检查、对着文档核 API 现状，一共改正了 14 条；其余 306 条只做了语法检查，没有逐条验证。

## 怎么用

在 GitHub 上打开 [cheatsheet.html](cheatsheet.html) 先看到的是源码，点右上角 **Download raw file** 保存，然后**双击打开即可**——单个 HTML 文件，无任何依赖、无需联网、无外部 JS/CSS。

功能：
- 🔍 实时搜索（函数名 / 中文说明 / 分类，支持中英文混合；空格隔开多个词时要求都出现，命中处会高亮），按 `/` 聚焦搜索框，`Esc` 清空；搜到以后按 `Enter` / `↓` 跳到下一条，`Shift+Enter` / `↑` 上一条
- 🔗 点函数名复制这一条的锚点链接（如 `#numpy-linalg-solve`）；用带锚点的网址打开会直接定位到那张卡片
- 🏷️ 按库切换（全部 / NumPy / pandas / scikit-learn / PyTorch）
- 📋 悬停卡片出现"复制"按钮，一键复制示例代码
- 🌙 深色 / 浅色模式：第一次打开跟着系统设置，手动点过之后记住你的选择
- 🖨 `Ctrl+P` 打印或存 PDF：只印词条，浅色排版，卡片不会被拆到两页
- 🧭 左侧分类目录导航，手机上自动收起、单列排

小技巧：浏览器自带的 `Ctrl+F` 也能用，没被筛选掉的卡片都在页面里。

![preview](preview.png)

## 生成 / 重建 HTML

词条数据维护在各 `data_*.py` 中，一条词条一行，格式为 `(函数名, 签名, 中文说明, 示例代码, 输出)`：

```python
("np.sign", "np.sign(x)", "符号函数：正→1，负→-1，零→0（动量策略仓位生成核心）",
 "np.sign([0.5, -0.5])", "array([ 1., -1.])"),
```

三步走：

1. **改词条**：编辑对应的 `data_*.py`（加新分类就多加一个 `("分类名", [...])`）。示例代码必须是合法 Python，测试会逐条做语法检查。改了内容记得把 `build_html.py` 顶部的 `DATA_UPDATED` 改成当月。
2. **重新生成**：`python build_html.py`——写到脚本同目录的 `cheatsheet.html`，也就是仓库里那一份；想写到别处加 `--out 路径`。终端最后几行就是上面那张表的数字。
3. **检查**：`python -m pytest -q`（见下一节），再看 `git diff --stat`：正常只有 `cheatsheet.html` 变化，每多一条词条体积大约增加 0.7 KB；要是 `data_*.py` 改了而 `cheatsheet.html` 没变，说明第 2 步漏了。

```bash
python build_html.py                    # → cheatsheet.html
python build_html.py --out out/c.html   # 生成到指定位置
```

加新库：新建 `data_xxx.py`（含 `LIB_NAME / LIB_ID / DATA`），在 `build_html.py` 的 `LIBS / LIB_META` 注册即可。

## 测试

```bash
python -m pytest -q
```

只需要 Python（3.10 及以上；CI 实测 3.10 和 3.14，更低版本没测过）和 pytest（`pip install pytest`），**不用装四个库本身**：示例代码只做语法检查（`ast.parse`），不执行。页面脚本里不碰 DOM 的几个函数（搜索分词、高亮切分、主题判定）用 Node 自带的测试跑（`tests/js/page.test.mjs`，不需要 npm），没装 Node 会自动跳过。CI 在 Python 3.10 和 3.14 上各跑一遍，并额外检查 `cheatsheet.html` 是不是重新生成过。

测试盯着这几件事：

- 每条词条是 5 个非空字符串，示例代码是合法 Python
- 生成的 HTML 里词条一条不少、顺序一致，没有空的说明或示例
- HTML 不引用外部资源（单文件、离线可用的承诺）
- 深色模式在 `<body>` 之前就定好主题；打印样式只印词条
- 搜索：多词都要命中、高亮不改动原文、正则特殊字符按字面处理、结果间跳转的下标算法
- 每张卡片的锚点 id 从函数名来，插一条新词条不会让别的 id 变
- 页眉日期和 `DATA_UPDATED` 一致
- 两次生成结果字节一致；`--out` 和默认输出路径的行为
- README 表格里的数字和 `data_*.py` 对得上

**把示例真的跑一遍**（可选）：本机装了四个库的话，可以加一个环境变量，让"自包含"的示例（不依赖 `df` / `X` / `model` 这类上下文变量的，目前 168 条）原样执行一遍，剩下 306 条会跳过并说明缺什么：

```bash
CHEATSHEET_RUN_EXAMPLES=1 python -m pytest -q   # Windows PowerShell: $env:CHEATSHEET_RUN_EXAMPLES=1
```

## 参与贡献

- **发现示例跑不通、说明有误**：开 Issue，写上函数名和你实际看到的结果。
- **想加词条**：fork → 在对应 `data_*.py` 里加一行 → 按上面"三步走"生成并跑测试 → 发 PR。
- **写示例的几条底线**：能不带上下文变量就不带（这样"把示例真的跑一遍"能替你验证）；带了的话签名里写清楚类型；NumPy 2 / pandas 3 已经移除的 API 不要再加，词条里遇到老 API 要注明。
- **取舍原则**：一个词条只讲一件事，示例控制在一两行；同一函数的近亲合并成一条（`np.log / log2 / log10`），不为了凑数拆开。

## 词条选择原则

不追求穷举全部 API（NumPy 有 600+ 函数、pandas 有 500+ 方法），而是覆盖**实际数据分析和量化工作流中高频出现的核心函数**，并给出尽量短、能照抄的示例。官方全量文档请见：

- NumPy: https://numpy.org/doc/stable/
- pandas: https://pandas.pydata.org/docs/
- scikit-learn: https://scikit-learn.org/stable/api/
- PyTorch: https://docs.pytorch.org/docs/stable/index.html

## License

MIT，全文见 [LICENSE](LICENSE)。词条里的示例代码可以随意取用。
