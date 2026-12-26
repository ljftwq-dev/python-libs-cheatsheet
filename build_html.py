# -*- coding: utf-8 -*-
"""构建《四库函数速查大全》单文件交互式 HTML。
用法: python build_html.py            → 在脚本同目录生成 cheatsheet.html
      python build_html.py --out 路径 → 生成到指定文件"""
import argparse
import html
import importlib
import re
from pathlib import Path

OUTPUT_NAME = "cheatsheet.html"

# 页眉上显示的"内容更新到"。改过词条内容就把它改成当月（格式 YYYY-MM）。
DATA_UPDATED = "2026-12"

LIBS = ["numpy", "pandas", "sklearn", "torch"]

LIB_META = {
    "numpy":  {"name": "NumPy",      "color": "#4dabf7", "icon": "𝑁"},
    "pandas": {"name": "pandas",     "color": "#e8a33d", "icon": "pd"},
    "sklearn": {"name": "scikit-learn", "color": "#f08c2e", "icon": "sk"},
    "torch":  {"name": "PyTorch",    "color": "#ee6c4d", "icon": "🔥"},
}


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def collect():
    libs = []
    total = 0
    for lib_id in LIBS:
        mod = importlib.import_module(f"data_{lib_id}")
        n = sum(len(entries) for _, entries in mod.DATA)
        total += n
        libs.append((lib_id, mod.LIB_NAME, mod.DATA, n))
    return libs, total


def entry_id(lib_id, name, used):
    """卡片的锚点 id：函数名里的字母数字（中文也算）留下，别的字符换成 -，
    例如 linalg.solve → numpy-linalg-solve、基础切片 → numpy-基础切片。
    id 只取决于函数名，中间插一条新词条不会让别的 id 变；撞名时加 -2、-3。"""
    slug = "-".join(filter(None, re.split(r"[^0-9a-z\u4e00-\u9fff]+", name.replace("_", " ").lower())))
    eid, n = f"{lib_id}-{slug}", 2
    while eid in used:
        eid, n = f"{lib_id}-{slug}-{n}", n + 1
    used.add(eid)
    return eid


def entry_card(lib_id, sec_name, e, used):
    name, sig, desc, code, out = e
    eid = entry_id(lib_id, name, used)
    hl = f'data-hl="{esc(name.lower())} {esc(sec_name.lower())} {esc(desc.lower())} {esc(sig.lower())}"'
    return f'''<div class="card lib-{lib_id}" {hl} id="{eid}">
  <div class="card-head"><span class="fname">{esc(name)}</span><span class="fsec">{esc(sec_name)}</span></div>
  <div class="fsig"><code>{esc(sig)}</code></div>
  <div class="fdesc">{esc(desc)}</div>
  <div class="fcode"><button class="copy-btn" title="复制代码">复制</button><pre><code>{esc(code)}</code></pre></div>
  <div class="fout"><span class="out-tag">输出</span><code>{esc(out)}</code></div>
</div>'''


def build(out_path=None):
    """生成 HTML。out_path 省略时写到脚本同目录的 cheatsheet.html（即仓库里那一份）。"""
    libs, total = collect()

    # 侧栏目录
    nav_parts = []
    tab_parts = ['<button class="tab active" data-lib="all">全部</button>']
    for lib_id, lib_name, data, n in libs:
        meta = LIB_META[lib_id]
        tab_parts.append(
            f'<button class="tab" data-lib="{lib_id}" style="--lc:{meta["color"]}">'
            f'{meta["name"]} <span class="cnt">{n}</span></button>')
        sec_items = []
        for si, (sec, entries) in enumerate(data, 1):
            sid = f"sec-{lib_id}-{si}"
            sec_items.append(f'<a class="nav-sec" href="#{sid}" data-lib="{lib_id}">{esc(sec)} <i>{len(entries)}</i></a>')
        nav_parts.append(
            f'<div class="nav-group" data-lib="{lib_id}"><div class="nav-lib" style="color:{meta["color"]}">{meta["name"]}</div>'
            + "".join(sec_items) + "</div>")

    # 正文
    body_parts = []
    used_ids = set()
    for lib_id, lib_name, data, n in libs:
        meta = LIB_META[lib_id]
        body_parts.append(f'<div class="lib-block" data-lib="{lib_id}">')
        body_parts.append(
            f'<h2 class="lib-title" style="--lc:{meta["color"]}">{meta["icon"]} {esc(meta["name"])}'
            f'<span class="lib-count">{n} 个函数 · {len(data)} 类</span></h2>')
        for si, (sec, entries) in enumerate(data, 1):
            sid = f"sec-{lib_id}-{si}"
            body_parts.append(f'<h3 class="sec-title" id="{sid}" data-lib="{lib_id}">{esc(sec)}<i>{len(entries)}</i></h3>')
            cards = [entry_card(lib_id, sec, e, used_ids) for e in entries]
            body_parts.append('<div class="grid">' + "".join(cards) + "</div>")
        body_parts.append("</div>")

    html_doc = TEMPLATE.replace("{{TOTAL}}", str(total)).replace("{{TABS}}", "".join(tab_parts)) \
        .replace("{{NAV}}", "".join(nav_parts)).replace("{{BODY}}", "".join(body_parts)) \
        .replace("{{DATE}}", DATA_UPDATED)
    out = Path(out_path) if out_path else Path(__file__).resolve().with_name(OUTPUT_NAME)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html_doc, encoding="utf-8")
    print(f"[OK] {out_path or OUTPUT_NAME}  词条总数: {total}")
    for _lib_id, lib_name, data, n in libs:
        print(f"     {lib_name:<12} {len(data):>2} 类 {n:>3} 条")


TEMPLATE = r'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>四库函数速查大全 · NumPy / pandas / sklearn / PyTorch</title>
<script>
/*== pure-begin ==*/
function resolveTheme(stored,systemDark){return stored==='dark'||stored==='light'?stored:(systemDark?'dark':'light')}
/*== pure-end ==*/
(function(){var t=null,s=false;try{t=localStorage.getItem('cheatsheet-theme')}catch(e){}
try{s=!!(window.matchMedia&&window.matchMedia('(prefers-color-scheme: dark)').matches)}catch(e){}
document.documentElement.setAttribute('data-theme',resolveTheme(t,s))})();
</script>
<style>
:root{
  --bg:#f6f7fb; --card:#ffffff; --text:#1f2430; --muted:#68718a; --border:#e3e6f0;
  --code-bg:#0f1524; --code-tx:#dce3f2; --out-bg:#f0f4ec; --accent:#3b6ef3;
  --shadow:0 1px 3px rgba(20,30,60,.07),0 4px 14px rgba(20,30,60,.05);
}
[data-theme=dark]{ --bg:#12141c; --card:#1b1f2b; --text:#e4e8f4; --muted:#98a1bb; --border:#2a3040;
  --code-bg:#0b0f1a; --code-tx:#d5ddf0; --out-bg:#1e2620; --shadow:0 1px 3px rgba(0,0,0,.4); color-scheme:dark; }
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:"Segoe UI","Microsoft YaHei",-apple-system,sans-serif;background:var(--bg);color:var(--text);line-height:1.6}
a{color:var(--accent);text-decoration:none}
/* 顶栏 */
.topbar{position:sticky;top:0;z-index:99;background:var(--card);border-bottom:1px solid var(--border);
  padding:14px 22px 10px;display:flex;flex-wrap:wrap;gap:12px;align-items:center;box-shadow:var(--shadow)}
.title{font-size:19px;font-weight:700;white-space:nowrap}
.title small{font-weight:400;color:var(--muted);font-size:12px;margin-left:8px}
.searchwrap{flex:1;min-width:260px;position:relative}
#search{width:100%;padding:10px 42px 10px 16px;font-size:15px;border:1.5px solid var(--border);
  border-radius:10px;background:var(--bg);color:var(--text);outline:none;transition:.2s}
#search:focus{border-color:var(--accent);box-shadow:0 0 0 3px rgba(59,110,243,.15)}
.kbd{position:absolute;right:12px;top:50%;transform:translateY(-50%);font-size:11px;color:var(--muted);
  border:1px solid var(--border);border-radius:5px;padding:1px 7px;background:var(--card)}
#stats{font-size:12.5px;color:var(--muted);white-space:nowrap}
#stats b{color:var(--accent)}
.theme-btn{border:1px solid var(--border);background:var(--card);color:var(--text);border-radius:9px;
  padding:8px 12px;cursor:pointer;font-size:14px}
/* 库切换 tabs */
.tabs{display:flex;gap:8px;flex-wrap:wrap;padding:12px 22px 0;position:sticky;top:63px;z-index:98;
  background:var(--bg);border-bottom:1px solid var(--border)}
.tab{border:1.5px solid var(--border);background:var(--card);color:var(--text);border-radius:20px;
  padding:6px 16px;font-size:14px;cursor:pointer;transition:.15s}
.tab .cnt{color:var(--muted);font-size:12px;margin-left:3px}
.tab.active{border-color:var(--lc,var(--accent));color:var(--lc,var(--accent));font-weight:600;
  background:color-mix(in srgb,var(--lc,var(--accent)) 10%,var(--card))}
/* 布局 */
.layout{display:flex;gap:22px;padding:20px 22px 60px;max-width:1720px;margin:0 auto}
.sidebar{width:200px;flex-shrink:0;position:sticky;top:120px;align-self:flex-start;
  max-height:calc(100vh - 140px);overflow-y:auto;font-size:13px}
.nav-lib{font-weight:700;margin:12px 0 4px;font-size:13.5px}
.nav-sec{display:flex;justify-content:space-between;color:var(--muted);padding:3px 8px;border-radius:6px}
.nav-sec:hover{background:var(--card);color:var(--text)}
.nav-sec i{font-style:normal;opacity:.6}
.main{flex:1;min-width:0}
/* 标题 */
.lib-title{font-size:22px;margin:26px 0 6px;padding-bottom:8px;border-bottom:3px solid var(--lc,#ccc)}
.lib-count{font-size:12.5px;font-weight:400;color:var(--muted);margin-left:12px}
.sec-title{font-size:16.5px;margin:26px 0 12px;color:var(--text);display:flex;align-items:center;gap:8px}
.sec-title i{font-style:normal;font-size:12px;color:var(--muted);background:var(--card);
  border:1px solid var(--border);border-radius:10px;padding:0 8px}
/* 卡片网格 */
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(395px,100%),1fr));gap:14px}
.card{background:var(--card);border:1px solid var(--border);border-left:4px solid var(--lc,var(--accent));
  border-radius:12px;padding:13px 16px;box-shadow:var(--shadow);transition:.15s;scroll-margin-top:120px}
.card:hover{transform:translateY(-2px)}
/* 用 #锚点 打开、或在结果间跳转时，当前这张卡片描一圈边 */
.card:target,.card.is-cur{outline:3px solid var(--accent);outline-offset:3px}
.card-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}
.fname{font-family:Consolas,"JetBrains Mono",monospace;font-weight:700;font-size:15.5px;color:var(--lc,var(--accent))}
.fname.link{cursor:pointer;border-bottom:1px dashed transparent}
.fname.link:hover{border-bottom-color:currentColor}
.fname.copied::after{content:"✓ 链接已复制";font-size:11px;font-weight:400;color:var(--muted);margin-left:6px}
.fsec{font-size:11px;color:var(--muted);white-space:nowrap;flex-shrink:0}
.fsig{margin-top:2px}
.fsig code{font-family:Consolas,monospace;font-size:12.5px;color:var(--muted);word-break:break-all}
.fdesc{font-size:13.5px;margin:7px 0 9px}
.fcode{position:relative}
.fcode pre{background:var(--code-bg);color:var(--code-tx);border-radius:8px;padding:10px 12px;
  overflow-x:auto;font-size:12.8px;font-family:Consolas,monospace;line-height:1.55}
.copy-btn{position:absolute;top:7px;right:7px;font-size:11px;padding:2px 9px;border-radius:6px;
  border:1px solid rgba(255,255,255,.25);background:rgba(255,255,255,.08);color:#aab6d4;cursor:pointer;opacity:0;transition:.15s}
.card:hover .copy-btn,.copy-btn:focus-visible{opacity:1}
.copy-btn:hover{background:rgba(255,255,255,.2)}
.fout{margin-top:7px;font-size:12.5px}
.fout code{font-family:Consolas,monospace;white-space:pre-wrap;word-break:break-all;color:#4a7c3f}
[data-theme=dark] .fout code{color:#93c47d}
.out-tag{font-size:10.5px;color:var(--muted);border:1px solid var(--border);border-radius:4px;
  padding:0 5px;margin-right:6px;vertical-align:1px}
/* 搜索高亮 */
mark{background:#ffe58a;color:inherit;border-radius:3px;padding:0 1px}
[data-theme=dark] mark{background:#7a5c00;color:#ffe58a}
#empty{display:none;text-align:center;color:var(--muted);padding:60px 0;font-size:15px}
.footer{text-align:center;color:var(--muted);font-size:12px;padding:20px}
/* 打印 / 存 PDF：只印词条，不管当前是深色还是浅色；卡片不拆到两页 */
@media print{
  @page{margin:10mm 12mm}
  :root,[data-theme=dark]{--bg:#fff;--card:#fff;--text:#000;--muted:#444;--border:#bbb;
    --code-bg:#f3f3f3;--code-tx:#000;--out-bg:#fff;--shadow:none;color-scheme:light}
  html,body{background:#fff;color:#000}
  .topbar,.tabs,.sidebar,.copy-btn,#empty{display:none!important}
  .layout{display:block;padding:0;max-width:none}
  .grid{display:block;columns:2;column-gap:12px}
  .card{box-shadow:none;outline:none;break-inside:avoid;page-break-inside:avoid}
  .lib-title,.sec-title{break-after:avoid;page-break-after:avoid}
  mark{background:none}
  .fout code{color:#2d5a1e}
  a{color:inherit}
}
@media (max-width:900px){ .sidebar{display:none} .layout{padding:14px} .title small{display:block;margin:4px 0 0;white-space:normal} }
</style>
</head>
<body>
<div class="topbar">
  <div class="title">四库函数速查大全<small>NumPy · pandas · scikit-learn · PyTorch｜{{TOTAL}} 个函数｜{{DATE}}</small></div>
  <div class="searchwrap">
    <input id="search" type="text" placeholder="搜索：函数名 / 说明 / 分类，多个词用空格隔开，如 rolling std …">
    <span class="kbd">/ 聚焦</span>
  </div>
  <span id="stats"></span>
  <button class="theme-btn" id="themeBtn" title="切换深浅色" aria-label="切换深色 / 浅色模式">🌙</button>
</div>
<div class="tabs">{{TABS}}</div>
<div class="layout">
  <nav class="sidebar">{{NAV}}</nav>
  <div class="main">
    {{BODY}}
    <div id="empty">没有匹配的函数，换个关键词试试～</div>
    <div class="footer">Made with ❤️ by GLM · 数据源：各库官方文档 · 单文件离线可用 · <a href="https://github.com/ljftwq-dev/python-libs-cheatsheet" target="_blank">GitHub 仓库</a></div>
  </div>
</div>
<script>
(function(){
  /*== pure-begin ==*/
  // 下面几个函数不碰 DOM，tests/js/page.test.mjs 会把它们单独抽出来测；改动请同步测试
  function escapeRegExp(s){return s.replace(/[.*+?^${}()|[\]\\]/g,'\\$&')}
  // 搜索词：去首尾空白、转小写、按空白切开后，每个词都要在卡片里出现
  function parseQuery(q){return q.trim().toLowerCase().split(/\s+/).filter(Boolean)}
  function cardMatches(haystack,terms){for(var i=0;i<terms.length;i++){if(haystack.indexOf(terms[i])<0)return false}return true}
  // 把一段纯文本按搜索词切成 [{t: 文本, hit: 是否命中}]，命中部分交给调用方包成 <mark>
  function highlightChunks(text,terms){
    if(!terms.length)return [{t:text,hit:false}];
    var alt=terms.slice().sort(function(a,b){return b.length-a.length}).map(escapeRegExp).join('|');
    var parts=text.split(new RegExp('('+alt+')','gi')),out=[],i;
    for(i=0;i<parts.length;i++){if(parts[i]!=='')out.push({t:parts[i],hit:i%2===1})}
    return out;
  }
  // 在结果间跳转的下标：还没选中时，向下从第 0 个开始、向上从最后一个开始；到头绕回
  function stepIndex(cur,count,step){if(!count)return -1;if(cur<0)return step>0?0:count-1;return (cur+step+count)%count}
  /*== pure-end ==*/
  var cards=[].slice.call(document.querySelectorAll('.card'));
  var secs=[].slice.call(document.querySelectorAll('.sec-title'));
  var libBlocks=[].slice.call(document.querySelectorAll('.lib-block'));
  var navSecs=[].slice.call(document.querySelectorAll('.nav-sec'));
  var navGroups=[].slice.call(document.querySelectorAll('.nav-group'));
  var tabs=[].slice.call(document.querySelectorAll('.tab'));
  var search=document.getElementById('search'),stats=document.getElementById('stats'),empty=document.getElementById('empty');
  var curLib='all';

  function setLib(lib){
    curLib=lib;
    tabs.forEach(function(t){t.classList.toggle('active',t.dataset.lib===lib)});
    navGroups.forEach(function(g){g.style.display=(lib==='all'||g.dataset.lib===lib)?'':'none'});
    apply();
  }
  tabs.forEach(function(t){t.addEventListener('click',function(){setLib(t.dataset.lib)})});

  // 高亮：拿纯文本重建节点，不走 innerHTML——旧写法在转义后的 HTML 上做替换，
  // 说明里的 & 会被拆成字面的 "&amp;"
  function hlText(el,terms){
    if(el.dataset.orig===undefined)el.dataset.orig=el.textContent;
    if(!terms.length){if(el.dataset.on){el.textContent=el.dataset.orig;delete el.dataset.on}return}
    el.textContent='';
    highlightChunks(el.dataset.orig,terms).forEach(function(ch){
      if(!ch.hit){el.appendChild(document.createTextNode(ch.t));return}
      var m=document.createElement('mark');m.textContent=ch.t;el.appendChild(m);
    });
    el.dataset.on='1';
  }

  function apply(){
    var q=search.value.trim().toLowerCase(),terms=parseQuery(q),shown=0;
    cards.forEach(function(c){
      var okLib=(curLib==='all'||c.classList.contains('lib-'+curLib));
      var show=okLib&&cardMatches(c.dataset.hl,terms);
      c.style.display=show?'':'none';
      if(show)shown++;
      var fn=c.querySelector('.fname'),fd=c.querySelector('.fdesc');
      if(show&&terms.length){hlText(fn,terms);hlText(fd,terms)}else{hlText(fn,[]);hlText(fd,[])}
    });
    // 隐藏没有可见卡片的分类标题和空区块
    secs.forEach(function(s){
      var lib=s.dataset.lib;
      if(curLib!=='all'&&lib!==curLib){s.style.display='none';return;}
      s.style.display='';
    });
    libBlocks.forEach(function(b){
      var okLib=(curLib==='all'||b.dataset.lib===curLib);
      var has= b.querySelectorAll('.card:not([style*="none"])').length>0;
      b.style.display=(okLib&&has)?'':'none';
    });
    // 分类标题跟随（同库块内无可见卡片则藏）
    secs.forEach(function(s){
      var next=s.nextElementSibling;
      var has=false;
      if(next){var cs=next.querySelectorAll('.card');for(var i=0;i<cs.length;i++){if(cs[i].style.display!=='none'){has=true;break;}}}
      if(curLib!=='all'&&s.dataset.lib!==curLib){has=false;}
      s.style.display=has?'':'none';
    });
    navSecs.forEach(function(a){
      var okLib=(curLib==='all'||a.dataset.lib===curLib);
      a.style.display=okLib?'':'none';
    });
    shownCount=shown;
    empty.style.display=shown?'none':'block';
    if(curEl){curEl.classList.remove('is-cur');curEl=null}   // 换了关键词或库，上次跳到的那张不再高亮
    renderStats('');
  }
  var shownCount=0;
  function renderStats(extra){
    var q=search.value.trim().toLowerCase();
    stats.textContent='';
    var b=document.createElement('b');b.textContent=shownCount;
    stats.appendChild(document.createTextNode('显示 '));stats.appendChild(b);
    stats.appendChild(document.createTextNode(' / {{TOTAL}} 个函数'+(q?' · 关键词「'+q+'」':'')+extra));
  }
  search.addEventListener('input',apply);

  // 在结果间跳转：搜索框里按 ↓ / Enter 到下一条，↑ / Shift+Enter 到上一条（像浏览器的查找条）
  var curEl=null;
  function stepResult(step){
    var vis=cards.filter(function(c){return c.style.display!=='none'});
    var i=stepIndex(vis.indexOf(curEl),vis.length,step);
    if(curEl)curEl.classList.remove('is-cur');
    curEl=vis[i];
    if(!curEl)return;
    curEl.classList.add('is-cur');curEl.scrollIntoView({block:'center'});
    renderStats(' · 第 '+(i+1)+' / '+vis.length+' 个');
  }
  search.addEventListener('keydown',function(e){
    if(e.isComposing||!search.value.trim())return;   // 输入法选字时按的 Enter 不算
    if(e.key==='ArrowDown'||e.key==='Enter'){e.preventDefault();stepResult(e.key==='Enter'&&e.shiftKey?-1:1)}
    else if(e.key==='ArrowUp'){e.preventDefault();stepResult(-1)}
  });
  document.addEventListener('keydown',function(e){
    if(e.key==='/'&&document.activeElement!==search){e.preventDefault();search.focus();}
    if(e.key==='Escape'){search.value='';apply();search.blur();}
  });

  // 词条锚点：点函数名复制带 #锚点 的链接（用 #锚点 打开页面时那张卡片会高亮，见 CSS :target）
  cards.forEach(function(c){
    var fn=c.querySelector('.fname');
    fn.title='点击复制本词条的链接';fn.classList.add('link');
    fn.addEventListener('click',function(){
      var url=location.href.split('#')[0]+'#'+c.id;
      try{history.replaceState(null,'','#'+c.id)}catch(e){}
      if(!navigator.clipboard)return;
      navigator.clipboard.writeText(url).then(function(){
        fn.classList.add('copied');setTimeout(function(){fn.classList.remove('copied')},1400);
      });
    });
  });

  // 复制按钮
  cards.forEach(function(c){
    var btn=c.querySelector('.copy-btn');
    btn.addEventListener('click',function(){
      var code=c.querySelector('.fcode code').innerText;
      navigator.clipboard.writeText(code).then(function(){
        btn.textContent='已复制';
        setTimeout(function(){btn.textContent='复制'},1400);
      });
    });
  });

  // 深浅色：<head> 里的脚本已经在首屏前定好主题（存过的偏好优先，否则跟系统）；
  // 这里负责按钮切换，以及用户没手动选过时跟着系统变
  var themeBtn=document.getElementById('themeBtn');
  function syncThemeBtn(){themeBtn.textContent=document.documentElement.getAttribute('data-theme')==='dark'?'☀️':'🌙'}
  function setTheme(t){document.documentElement.setAttribute('data-theme',t);syncThemeBtn()}
  themeBtn.addEventListener('click',function(){
    var t=document.documentElement.getAttribute('data-theme')==='dark'?'light':'dark';
    setTheme(t);try{localStorage.setItem('cheatsheet-theme',t)}catch(e){}
  });
  try{
    if(!localStorage.getItem('cheatsheet-theme')&&window.matchMedia){
      var mq=window.matchMedia('(prefers-color-scheme: dark)');
      var onSystem=function(){setTheme(resolveTheme(null,mq.matches))};
      mq.addEventListener?mq.addEventListener('change',onSystem):mq.addListener(onSystem);
    }
  }catch(e){}
  syncThemeBtn();

  apply();
})();
</script>
</body>
</html>'''


def main(argv=None):
    parser = argparse.ArgumentParser(description="构建《四库函数速查大全》单文件交互式 HTML")
    parser.add_argument("--out", default=None,
                        help=f"输出文件路径，默认是脚本同目录的 {OUTPUT_NAME}")
    build(parser.parse_args(argv).out)


if __name__ == "__main__":
    main()
