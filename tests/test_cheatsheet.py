# -*- coding: utf-8 -*-
"""cheatsheet 的回归测试：词条数据完整、示例代码语法正确、HTML 里词条一个不少、README 数字对得上。

只依赖标准库 + pytest，不需要安装 NumPy / pandas / scikit-learn / PyTorch：
示例代码只做语法检查（ast.parse），不执行。
"""
import ast
import os
import re
import shutil
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import pytest

import build_html

ROOT = Path(__file__).resolve().parent.parent


def build_html_text(tmp_path):
    """生成到临时目录并把 HTML 读回来。"""
    out = tmp_path / "cheatsheet.html"
    build_html.build(out)
    return out.read_text(encoding="utf-8")


def css_rule_block(css, header):
    """取出 CSS 里 header 之后那个配平的 {…} 块的内容。"""
    i = css.index(header)
    j = css.index("{", i) + 1
    depth, start = 1, j
    while depth:
        depth += {"{": 1, "}": -1}.get(css[j], 0)
        j += 1
    return css[start:j - 1]


def flat_entries():
    """把四个 data_*.py 摊平成 (库 id, 分类名, 词条五元组) 列表。"""
    return [(lib_id, sec, e)
            for lib_id, _name, data, _n in build_html.collect()[0]
            for sec, entries in data
            for e in entries]


class _CardText(HTMLParser):
    """按出现顺序收集卡片里的文本字段（实体已反转义）。

    fields["code"] 依次是每张卡片的 签名 / 示例 / 输出 三段；
    hl 是每张卡片搜索用的 data-hl 索引串，ids 是每张卡片的锚点 id。
    """
    LEAVES = {("span", "fname"): "fname", ("span", "fsec"): "fsec",
              ("div", "fdesc"): "fdesc", ("code", ""): "code"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.fields = {k: [] for k in ("fname", "fsec", "fdesc", "code")}
        self.hl = []
        self.ids = []
        self._key = self._tag = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        classes = a.get("class", "").split()
        if tag == "div" and "card" in classes:
            self.ids.append(a.get("id"))
        if "data-hl" in a:
            self.hl.append(a["data-hl"])
        key = self.LEAVES.get((tag, a.get("class", "")))
        if key:
            self._key, self._tag, self._buf = key, tag, []

    def handle_data(self, data):
        if self._key:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._key and tag == self._tag:
            self.fields[self._key].append("".join(self._buf))
            self._key = None


def rendered_cards(doc):
    """从 HTML 里抽出 ([(函数名, 分类, 说明, 签名, 示例, 输出), ...], [data-hl, ...], [锚点 id, ...])。"""
    p = _CardText()
    p.feed(doc)
    f = p.fields
    n = len(f["fname"])
    assert len(f["fsec"]) == len(f["fdesc"]) == len(p.hl) == len(p.ids) == n, \
        "卡片的函数名 / 分类 / 说明 / 索引 / id 数量不一致"
    assert len(f["code"]) == 3 * n, "每张卡片应有 签名 / 示例 / 输出 三段 code"
    cards = [(name, sec, desc, *f["code"][3 * i:3 * i + 3])
             for i, (name, sec, desc) in enumerate(zip(f["fname"], f["fsec"], f["fdesc"]))]
    return cards, p.hl, p.ids


def expected_cards():
    """data_*.py 里应该被渲染出来的卡片，顺序 = build_html.collect() 的顺序。"""
    return [(name, sec, desc, sig, code, out)
            for _lib, sec, (name, sig, desc, code, out) in flat_entries()]


def test_entries_are_well_formed():
    """每条词条是 5 个非空字符串：函数名、签名、说明、示例、输出。"""
    bad = [f"[{lib}] {sec}: {e!r}" for lib, sec, e in flat_entries()
           if not (isinstance(e, tuple) and len(e) == 5
                   and all(isinstance(x, str) and x.strip() for x in e))]
    assert not bad, "词条必须是 5 个非空字符串:\n" + "\n".join(bad)


def test_example_code_parses():
    """示例代码必须是合法 Python。只做语法检查、不执行（很多示例依赖上下文里的 df / X / model）。"""
    bad = []
    for lib, _sec, (name, _sig, _desc, code, _out) in flat_entries():
        try:
            ast.parse(code)
        except SyntaxError as exc:
            bad.append(f"[{lib}] {name}: {code!r} -> {exc.msg}")
    assert not bad, "示例代码不是合法 Python:\n" + "\n".join(bad)


def test_build_renders_every_entry(tmp_path):
    """生成的 HTML 里每条词条按顺序渲染成一张卡片，没有空的说明或示例。"""
    out = tmp_path / "cheatsheet.html"
    build_html.build(out)
    cards, hl, _ids = rendered_cards(out.read_text(encoding="utf-8"))
    assert cards == expected_cards()
    # 搜索索引 = 函数名 / 分类 / 说明 / 签名 四段小写拼接，少一段就搜不到
    assert hl == [" ".join(x.lower() for x in c[:4]) for c in expected_cards()]


def test_entry_ids_are_stable(tmp_path, monkeypatch):
    """锚点 id 从函数名来（numpy-linalg-solve、numpy-基础切片），插一条新词条不会让别的 id 变。"""
    out = tmp_path / "a.html"
    build_html.build(out)
    before = rendered_cards(out.read_text(encoding="utf-8"))[2]
    assert len(set(before)) == len(before), "锚点 id 不能重复"
    assert {"numpy-linalg-solve", "numpy-基础切片", "pandas-df-loc", "pandas-df-loc-时间切片"} <= set(before)
    assert all(re.fullmatch(r"[a-z]+-[\w-]+", i) for i in before), "id 里只能有字母数字、中文和 -"
    # 在 NumPy 最前面插一个分类、一条词条：原来 474 张卡片的 id 一个都不能变
    import data_numpy
    monkeypatch.setattr(data_numpy, "DATA", [("新分类", [("demo.entry", "demo(x)", "占位", "demo()", "无")])]
                                        + [(s, list(es)) for s, es in data_numpy.DATA])
    build_html.build(tmp_path / "b.html")
    after = rendered_cards((tmp_path / "b.html").read_text(encoding="utf-8"))[2]
    assert after[0] == "numpy-demo-entry"
    assert after[1:] == before


def test_build_is_deterministic(tmp_path):
    """同样的数据生成两次，字节完全一致（CI 靠这个判断 cheatsheet.html 有没有重新生成）。"""
    a, b = tmp_path / "a.html", tmp_path / "b.html"
    build_html.build(a)
    build_html.build(b)
    assert a.read_bytes() == b.read_bytes()


def test_html_is_single_file_and_offline(tmp_path):
    """README 承诺"单文件、离线可用"：不引用外部资源，模板占位符全部替换掉。"""
    doc = build_html_text(tmp_path)
    assert not re.search(r"<(?:script|img|iframe|link|video|audio|source)\b[^>]*\bsrc\s*=", doc, re.I)
    assert not re.search(r"<link\b", doc, re.I)
    for marker in ("{{TOTAL}}", "{{TABS}}", "{{NAV}}", "{{BODY}}", "{{DATE}}"):
        assert marker not in doc, f"模板占位符 {marker} 没有被替换"


def test_theme_is_decided_before_the_body(tmp_path):
    """深色模式：主题要在 <body> 之前定好（存过的偏好优先，否则跟系统），否则深色用户先看到一屏浅色。"""
    doc = build_html_text(tmp_path)
    head, body = doc.split("<body>", 1)
    head_script = head[head.index("<script>"):]
    for needle in ("resolveTheme(t,s)", "localStorage.getItem('cheatsheet-theme')",
                   "matchMedia('(prefers-color-scheme: dark)')", "setAttribute('data-theme'"):
        assert needle in head_script, needle
    # 正文里的脚本只负责按钮切换和跟随系统变化，不再自己读偏好来决定初始主题
    assert "setAttribute('data-theme'" in body and "resolveTheme(null,mq.matches)" in body


def test_print_stylesheet_prints_entries_only(tmp_path):
    """打印 / 存 PDF：顶栏、库切换、侧栏、复制按钮不印；深色模式下也按浅色印；卡片不拆页。"""
    css = re.search(r"<style>(.*?)</style>", build_html_text(tmp_path), re.S).group(1)
    block = css_rule_block(css, "@media print")
    assert "@page{margin:" in block, "打印要留页边距"
    assert re.search(r"\.topbar[^{}]*\.tabs[^{}]*\.sidebar[^{}]*\.copy-btn[^{}]*\{display:none!important\}", block)
    assert re.search(r":root,\[data-theme=dark\]\{[^}]*--code-bg:#f", block), "打印时深色变量要换回浅色"
    assert re.search(r"\.card\{[^}]*break-inside:avoid", block)
    assert ".grid{display:block" in block, "打印时不用 grid（grid 分页不可靠），改用分栏"


def test_header_shows_data_updated(tmp_path):
    """页眉上的日期来自 build_html.DATA_UPDATED（YYYY-MM），改词条内容时要一起更新它。"""
    doc = build_html_text(tmp_path)
    assert re.fullmatch(r"\d{4}-\d{2}", build_html.DATA_UPDATED)
    assert f"个函数｜{build_html.DATA_UPDATED}<" in doc


def test_page_script_logic_with_node(tmp_path):
    """页面脚本里不碰 DOM 的函数（搜索分词 / 高亮切分 / 主题判定）用 Node 自带的测试跑；没装 Node 就跳过。"""
    node = shutil.which("node")
    if not node:
        pytest.skip("没装 Node，跳过页面脚本测试")
    out = tmp_path / "cheatsheet.html"
    build_html.build(out)
    env = dict(os.environ, CHEATSHEET_HTML=str(out))
    r = subprocess.run([node, "--test", str(ROOT / "tests" / "js" / "page.test.mjs")],
                       cwd=tmp_path, env=env, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    m = re.search(r"(?:# |ℹ )tests (\d+)", r.stdout)
    assert m and int(m.group(1)) >= 5, "Node 测试没跑起来:\n" + r.stdout + r.stderr


def test_readme_table_matches_data():
    """README 表格里的 词条数 / 分类数 必须等于 data_*.py 里实际的数量。"""
    libs, total = build_html.collect()
    table = {}
    for line in (ROOT / "README.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip().strip("*") for c in line.split("|")[1:-1]]
        if len(cells) == 3 and cells[1].isdigit() and cells[2].isdigit():
            table[cells[0]] = (int(cells[1]), int(cells[2]))
    assert set(table) == {name for _id, name, _data, _n in libs} | {"合计"}, \
        "README 里的数字表格和 data_*.py 对不上（格式变了就同步改这个测试）"
    for _id, name, data, n in libs:
        assert table[name] == (n, len(data)), \
            f"README 里 {name} 的数字错了，以 python build_html.py 的输出为准"
    assert table["合计"] == (total, sum(len(data) for _id, _name, data, _n in libs))


def _run(args, cwd):
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8")


def test_cli_out_flag_writes_where_asked(tmp_path):
    """从别的目录启动也能跑：--out 指到哪就写到哪，当前目录不留文件。"""
    out = tmp_path / "sub" / "c.html"
    r = _run([str(ROOT / "build_html.py"), "--out", str(out)], cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert f"词条总数: {build_html.collect()[1]}" in r.stdout
    assert out.stat().st_size > 100_000
    assert not (tmp_path / "cheatsheet.html").exists()


def test_cli_default_output_is_next_to_script(tmp_path):
    """不带 --out 时写到脚本同目录的 cheatsheet.html，而不是当前工作目录。"""
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    for f in ["build_html.py", "data_numpy.py", "data_pandas.py", "data_sklearn.py", "data_torch.py"]:
        shutil.copy2(ROOT / f, pkg / f)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    r = _run([str(pkg / "build_html.py")], cwd=elsewhere)
    assert r.returncode == 0, r.stderr
    assert (pkg / "cheatsheet.html").stat().st_size > 100_000
    assert not (elsewhere / "cheatsheet.html").exists()
