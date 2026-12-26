// 页面脚本里"不碰 DOM"的那几个函数的测试。
// 这些函数写在 cheatsheet.html 的 /*== pure-begin ==*/ … /*== pure-end ==*/ 之间，
// 这里把它们从生成好的 HTML 里抽出来执行（不需要浏览器，也不需要装任何 npm 包）。
//
// 用法: CHEATSHEET_HTML=<cheatsheet.html 路径> node --test tests/js/page.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";

const html = readFileSync(process.env.CHEATSHEET_HTML, "utf8");
const blocks = [...html.matchAll(/\/\*== pure-begin ==\*\/([\s\S]*?)\/\*== pure-end ==\*\//g)].map((m) => m[1]);
assert.ok(blocks.length >= 2, "HTML 里应有两段 pure 代码（主题判定 + 搜索）");
const api = new Function(
  blocks.join("\n") +
    "\nreturn { escapeRegExp, parseQuery, cardMatches, highlightChunks, resolveTheme, stepIndex };",
)();

test("pure 函数确实被页面脚本调用（测的不是死代码）", () => {
  assert.match(html, /cardMatches\(c\.dataset\.hl,terms\)/);
  assert.match(html, /highlightChunks\(el\.dataset\.orig,terms\)/);
  assert.match(html, /resolveTheme\(t,s\)/);
  assert.match(html, /stepIndex\(vis\.indexOf\(curEl\),vis\.length,step\)/);
  assert.doesNotMatch(html, /el\.innerHTML=orig/, "高亮不该再走 innerHTML");
});

test("parseQuery: 去首尾空白、转小写、按空白分词", () => {
  assert.deepEqual(api.parseQuery(""), []);
  assert.deepEqual(api.parseQuery("   "), []);
  assert.deepEqual(api.parseQuery("rolling std"), ["rolling", "std"]);
  assert.deepEqual(api.parseQuery("  Rolling   STD "), ["rolling", "std"]);
  assert.deepEqual(api.parseQuery("缺失值 填充"), ["缺失值", "填充"]);
});

test("cardMatches: 空格隔开的词都要出现；没有词时全部匹配", () => {
  const haystack = "df.rolling 时间序列（量化核心） 滚动窗口 n 期 rolling(n).mean() df['ret'].rolling(3).mean()";
  assert.equal(api.cardMatches(haystack, []), true);
  assert.equal(api.cardMatches(haystack, ["rolling"]), true);
  assert.equal(api.cardMatches(haystack, ["rolling", "mean"]), true);
  assert.equal(api.cardMatches(haystack, ["rolling", "std"]), false);
});

test("highlightChunks: 命中的词单独成段，拼回去一字不差", () => {
  const text = "布尔数组的与/或/非/异或（& | ~ ^ 等价但要注意括号）";
  assert.deepEqual(api.highlightChunks(text, []), [{ t: text, hit: false }]);
  const chunks = api.highlightChunks(text, ["&", "或"]);
  assert.equal(chunks.map((c) => c.t).join(""), text);
  assert.deepEqual(chunks.filter((c) => c.hit).map((c) => c.t), ["或", "或", "&"]);
  assert.deepEqual(
    chunks.map((c) => c.hit),
    [false, true, false, true, false, true, false],
  );
});

test("highlightChunks: 不分大小写，保留原文大小写；多个词都高亮", () => {
  const chunks = api.highlightChunks("Rolling MEAN", ["rolling", "mean"]);
  assert.deepEqual(chunks, [
    { t: "Rolling", hit: true },
    { t: " ", hit: false },
    { t: "MEAN", hit: true },
  ]);
});

test("highlightChunks: 搜索词里的正则特殊字符按字面处理", () => {
  assert.equal(api.escapeRegExp("a.b*(x)"), "a\\.b\\*\\(x\\)");
  const text = "a.b (x) [y] {z} c";
  const chunks = api.highlightChunks(text, ["(x)", "[y]", "a.b", "{z}"]);
  assert.equal(chunks.map((c) => c.t).join(""), text);
  assert.deepEqual(chunks.filter((c) => c.hit).map((c) => c.t), ["a.b", "(x)", "[y]", "{z}"]);
});

test("highlightChunks: 一个词是另一个的前缀时，按长的算", () => {
  const chunks = api.highlightChunks("np.linalg.norm np", ["np", "linalg.norm"]);
  assert.deepEqual(chunks, [
    { t: "np", hit: true },
    { t: ".", hit: false },
    { t: "linalg.norm", hit: true },
    { t: " ", hit: false },
    { t: "np", hit: true },
  ]);
});

test("resolveTheme: 存过的偏好优先，没存过就跟系统，存了乱码也跟系统", () => {
  assert.equal(api.resolveTheme(null, true), "dark");
  assert.equal(api.resolveTheme(null, false), "light");
  assert.equal(api.resolveTheme("dark", false), "dark");
  assert.equal(api.resolveTheme("light", true), "light");
  assert.equal(api.resolveTheme("blue", true), "dark");
  assert.equal(api.resolveTheme("blue", false), "light");
});

test("stepIndex: 结果间跳转，没选中时向下从 0 开始、向上从最后一个开始，到头绕回", () => {
  assert.equal(api.stepIndex(-1, 5, 1), 0);
  assert.equal(api.stepIndex(-1, 5, -1), 4);
  assert.equal(api.stepIndex(0, 5, -1), 4);
  assert.equal(api.stepIndex(4, 5, 1), 0);
  assert.equal(api.stepIndex(2, 5, 1), 3);
  assert.equal(api.stepIndex(2, 5, -1), 1);
  assert.equal(api.stepIndex(0, 1, 1), 0);
  assert.equal(api.stepIndex(-1, 0, 1), -1);
});
