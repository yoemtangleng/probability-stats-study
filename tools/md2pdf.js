#!/usr/bin/env node
// 把 Obsidian 笔记（.md）转成可打印的 A4 PDF，放在 .md 旁边。
// 用法：node tools/md2pdf.js "mock-exams/模拟卷01/概率统计 模拟卷01 试卷.md" [更多 .md ...]
// 支持的写法（模拟卷用到的就这些）：
//   # / ## / ### 标题；空行分段（段内换行保留）；**粗体**
//   $行内$ 与 $$独立公式$$（KaTeX 离线渲染，tools/katex/ 里自带）
//   | 表格 |；> [!tip] 标题 形式的 Obsidian callout
//   ![[图.svg]]（和 .md 同一文件夹）；<div class="page-break"></div> 分页；<div class="space"></div> 答题空白
// 依赖：Node.js + 本机 Google Chrome（无头打印），不联网。

const fs = require('fs');
const path = require('path');
const os = require('os');
const { execFileSync } = require('child_process');
const katex = require('./katex/katex.min.js');

const KATEX_DIR = path.join(__dirname, 'katex');
const CHROME = process.env.CHROME_PATH || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';

function katexCss() {
  let css = fs.readFileSync(path.join(KATEX_DIR, 'katex.min.css'), 'utf8');
  // 只保留 woff2，并内嵌成 base64，保证打印时字体一定在
  css = css.replace(/src:([^;}]*)/g, (m, src) => {
    const w = src.match(/url\(fonts\/([^)]+\.woff2)\)/);
    if (!w) return m;
    const b64 = fs.readFileSync(path.join(KATEX_DIR, 'fonts', w[1])).toString('base64');
    return `src:url(data:font/woff2;base64,${b64}) format("woff2")`;
  });
  return css;
}

const esc = s => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
const tex = (src, display) => katex.renderToString(src, { displayMode: display, throwOnError: true, strict: false });

function inline(s) {
  // 先把 **粗体** 换成标记（粗体里可以有公式），再分出公式
  s = s.replace(/\*\*(.+?)\*\*/g, '\u0001$1\u0002');
  const parts = s.split(/(\$[^$\n]+?\$)/g);
  return parts.map(p => {
    if (/^\$[^$]+\$$/.test(p)) return tex(p.slice(1, -1), false);
    return esc(p);
  }).join('').replace(/\u0001/g, '<b>').replace(/\u0002/g, '</b>');
}

function splitRow(line) {
  return line.trim().replace(/^\|/, '').replace(/\|$/, '').split('|').map(c => c.trim());
}

function renderBlocks(lines, dir) {
  let out = '';
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    const t = line.trim();
    if (t === '') { i++; continue; }

    let m;
    if ((m = t.match(/^(#{1,4})\s+(.*)$/))) {
      const n = m[1].length;
      out += `<h${n}>${inline(m[2])}</h${n}>\n`; i++; continue;
    }
    if (/^<div[^>]*>\s*<\/div>$/.test(t)) { out += t + '\n'; i++; continue; }
    if ((m = t.match(/^!\[\[(.+?)\]\]$/))) {
      const f = path.join(dir, m[1]);
      let body = fs.existsSync(f) ? fs.readFileSync(f, 'utf8') : `<p>（缺图：${esc(m[1])}）</p>`;
      body = body.replace(/<\?xml[^>]*>/, '');
      out += `<div class="fig">${body}</div>\n`; i++; continue;
    }
    if (t.startsWith('$$')) {
      let buf = t;
      while (!(buf.length > 2 && buf.endsWith('$$')) && i + 1 < lines.length) { i++; buf += '\n' + lines[i].trim(); }
      out += tex(buf.slice(2, -2).trim(), true) + '\n'; i++; continue;
    }
    if (t.startsWith('|')) {
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith('|')) { rows.push(splitRow(lines[i])); i++; }
      const head = rows[0];
      const isSep = r => r.every(c => /^:?-+:?$/.test(c));
      const body = rows.slice(1).filter(r => !isSep(r));
      // 分隔行写 :-- 的列左对齐，其余居中
      const al = (rows.find(isSep) || []).map(c => /^:-+$/.test(c) ? ' class="l"' : '');
      out += '<table><thead><tr>' + head.map((c, k) => `<th${al[k] || ''}>${inline(c)}</th>`).join('') + '</tr></thead><tbody>' +
        body.map(r => '<tr>' + r.map((c, k) => `<td${al[k] || ''}>${inline(c)}</td>`).join('') + '</tr>').join('') + '</tbody></table>\n';
      continue;
    }
    if (t.startsWith('>')) {
      const inner = [];
      while (i < lines.length && lines[i].trim().startsWith('>')) { inner.push(lines[i].trim().replace(/^>\s?/, '')); i++; }
      let type = 'note', title = '';
      if ((m = inner[0].match(/^\[!(\w+)\]\s*(.*)$/))) { type = m[1].toLowerCase(); title = m[2]; inner.shift(); }
      out += `<div class="callout c-${type}">` + (title ? `<div class="ct">${inline(title)}</div>` : '') +
        renderBlocks(inner, dir) + '</div>\n';
      continue;
    }
    // 普通段落：一直读到空行或其它块
    const para = [];
    while (i < lines.length) {
      const u = lines[i].trim();
      if (u === '' || /^(#{1,4}\s|\||>|\$\$|!\[\[|<div)/.test(u)) break;
      if (u.includes('$$')) throw new Error('独立公式 $$…$$ 要单独占一行（前面空一行）：' + u.slice(0, 60));
      para.push(inline(u)); i++;
    }
    out += '<div class="para">' + para.map(l => `<div class="ln">${l}</div>`).join('') + '</div>\n';
  }
  return out;
}

const CSS = `
@page{size:A4;margin:16mm 16mm 18mm}
@page{@bottom-center{content:"第 " counter(page) " 页 / 共 " counter(pages) " 页";font-size:9pt;color:#666}}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:"Songti SC","STSong","Noto Serif CJK SC",serif;font-size:11.5pt;line-height:1.75;color:#111;margin:0}
h1{font-size:19pt;text-align:center;margin:0 0 6px}
h2{font-size:14pt;margin:18px 0 6px;border-bottom:1px solid #999;padding-bottom:2px;break-after:avoid}
h3{font-size:12pt;margin:12px 0 4px;break-after:avoid}
p,.para{margin:4px 0}.ln{margin:1px 0}.ln:has(.mfrac),.ln:has(.overline){line-height:2.7}
table{border-collapse:collapse;margin:6px auto;break-inside:avoid}
th,td{border:1px solid #555;padding:3px 9px;text-align:center;font-weight:normal}
thead th{background:#f2f2f2;white-space:nowrap}
th.l,td.l{text-align:left}
tr{break-inside:avoid}
.katex{font-size:1.08em}
.katex-display{margin:6px 0;break-inside:avoid}
.callout{border-left:4px solid #888;background:#f6f6f6;border-radius:4px;padding:4px 12px;margin:6px 0;break-inside:avoid;font-size:10.5pt}
.callout .ct{font-weight:bold;font-family:"PingFang SC",sans-serif;font-size:9.5pt;margin-bottom:2px}
.callout table{margin:4px 0}
.c-tip{border-color:#2a9d8f;background:#eef8f6}.c-tip .ct{color:#1f7a6f}
.c-success{border-color:#2f8f3a;background:#eef7ef}.c-success .ct{color:#2f7a37}
.c-warning{border-color:#d08a1f;background:#fdf5e8}.c-warning .ct{color:#a96c10}
.c-info,.c-note{border-color:#3b75c4;background:#eef3fb}.c-info .ct,.c-note .ct{color:#2d5e9e}
.fig{text-align:center;margin:6px 0;break-inside:avoid}
.para:has(+ .fig){break-after:avoid}
.page-break{break-after:page}
.space{height:62mm}.space.big{height:110mm}
`;

function build(mdPath) {
  const abs = path.resolve(mdPath);
  const dir = path.dirname(abs);
  let md = fs.readFileSync(abs, 'utf8').replace(/^---\n[\s\S]*?\n---\n/, '');
  const body = renderBlocks(md.split('\n'), dir);
  const title = path.basename(abs, '.md');
  const html = `<!doctype html><html lang="zh"><head><meta charset="utf-8"><title>${esc(title)}</title>
<style>${katexCss()}</style><style>${CSS}</style></head><body>${body}</body></html>`;
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'md2pdf-')), 'page.html');
  fs.writeFileSync(tmp, html);
  const pdf = path.join(dir, title + '.pdf');
  execFileSync(CHROME, ['--headless=new', '--disable-gpu', '--no-pdf-header-footer',
    `--print-to-pdf=${pdf}`, 'file://' + tmp], { stdio: 'ignore' });
  if (process.env.KEEP_HTML) fs.copyFileSync(tmp, path.join(dir, title + '.print.html'));
  console.log('PDF:', pdf);
}

const args = process.argv.slice(2);
if (!args.length) { console.error('用法：node tools/md2pdf.js <文件.md> [...]'); process.exit(1); }
args.forEach(build);
