"""整题画面：把一道二维题的所有小问画成一组小图（白底 SVG，给 Obsidian 和 PDF 用）。

用法：python3 tools/region_svg.py        # 重新生成模拟卷 01–05 的图
规则：每个小问至少一张图；绿色是区域，深绿是要算的那一块；
      橙色线是「固定一个数以后画的线」，标出「进」「出」（下限、上限）。
"""
import os

G, O, B, K = '#1D9E75', '#D85A30', '#1F5FA8', '#222'
X0, Y0 = 60, 200          # 原点在小图里的位置
CW, RH = 340, 258         # 每张小图的宽、高


def sub(a, b):
    return f'f<tspan dy="4" font-size="10">{a}</tspan><tspan dy="-4">({b})</tspan>'


class Panel:
    def __init__(self, title, caption, unit=150):
        self.u, self.title, self.caption = unit, title, caption
        self.back, self.front = [], []

    def p(self, x, y):
        return round(X0 + self.u * x, 1), round(Y0 - self.u * y, 1)

    def poly(self, pts, dark=False, stroke=True):
        s = ' '.join('%g,%g' % self.p(*q) for q in pts)
        st = f' stroke="{G}" stroke-width="1.5"' if stroke else ''
        self.back.append(f'<polygon points="{s}" fill="{G}" fill-opacity="{0.45 if dark else 0.18}"{st}/>')
        return self

    def line(self, a, b, color=G, dash=False, w=1.5):
        (x1, y1), (x2, y2) = self.p(*a), self.p(*b)
        d = ' stroke-dasharray="4 4"' if dash else ''
        self.front.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{w}"{d}/>')
        return self

    def cut(self, a, b, lin, lout):
        """橙色线：a 进，b 出；lin / lout 是「进」「出」两个字的位置 (x, y, 对齐)，单位是像素。"""
        self.line(a, b, O, w=3.5)
        for q in (a, b):
            x, y = self.p(*q)
            self.front.append(f'<circle cx="{x}" cy="{y}" r="4.5" fill="{O}"/>')
        self.t(*lin[:2], '进', lin[2], bold=True)
        self.t(*lout[:2], '出', lout[2], bold=True)
        return self

    def t(self, x, y, s, a='start', bold=False, size=12):
        w = ' font-weight="600"' if bold else ''
        self.front.append(f'<text x="{x}" y="{y}" text-anchor="{a}" font-size="{14 if bold else size}"{w} fill="{K}">{s}</text>')
        return self

    def svg(self, n):
        ax = (f'<g stroke="#777" fill="none"><path d="M36 200H256M251 196L257 200L251 204"/>'
              f'<path d="M60 218V30M56 35L60 29L64 35"/></g>'
              f'<text x="50" y="38" text-anchor="end" font-size="12" fill="{K}">y</text>'
              f'<text x="254" y="216" font-size="12" fill="{K}">x</text>')
        head = f'<text x="20" y="14" font-size="14" font-weight="600" fill="{K}">图 {n}　{self.title}</text>'
        cap = f'<text x="20" y="238" font-size="13" fill="{O}">{self.caption}</text>'
        return head + ''.join(self.back) + ax + ''.join(self.front) + cap


def write(path, panels):
    rows = (len(panels) + 1) // 2
    w, h = 2 * CW, rows * RH + 6
    s = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="600" height="{round(600 * h / w)}" '
         f'font-family="PingFang SC, Songti SC, sans-serif">\n<rect width="{w}" height="{h}" fill="#ffffff"/>\n')
    for i, p in enumerate(panels):
        s += f'<g transform="translate({CW * (i % 2)},{8 + RH * (i // 2)})">{p.svg(i + 1)}</g>\n'
    with open(path, 'w', encoding='utf-8') as f:
        f.write(s + '</svg>\n')


R, L, M = 'start', 'end', 'middle'
LT = '&lt;'


def juan01():
    tri = [(0, 0), (1, 0), (1, 1)]

    def base(title, cap, y0=True, x1=(210, 40, M)):
        p = Panel(title, cap).poly(tri).t(178, 66, 'y = x', L)
        p.t(x1[0], x1[1], 'x = 1', x1[2])
        return p.t(135, 216, 'y = 0', M) if y0 else p
    a = base(f'区域 0 {LT} y {LT} x {LT} 1', '三条边围出的三角形', x1=(218, 130, R))
    a.t(54, 216, '(0, 0)', L).t(210, 216, '(1, 0)', M).t(210, 40, '(1, 1)', M)
    b = base('(1) 求 ' + sub('X', 'x') + '：竖线', 'y 从 0 到 x', y0=False).cut((.6, 0), (.6, .6), (158, 216, R), (140, 106, L))
    c = base('(1) 求 ' + sub('Y', 'y') + '：横线', 'x 从 y 到 1').cut((.4, .4), (1, .4), (111, 136, L), (219, 145, R))
    d = base(f'(2) P{{X + Y {LT} 1}}：深色，横线', 'x 从 y 到 1 − y；y 从 0 到 ½')
    d.poly([(0, 0), (1, 0), (.5, .5)], dark=True, stroke=False).line((0, 1), (1, 0)).t(84, 58, 'x + y = 1').t(150, 133, '(½, ½)')
    d.cut((.2, .2), (.8, .2), (82, 164, L), (189, 166, R))
    e = base('(3) 求 ' + sub('Z', 'z') + f'，0 {LT} z {LT} 1：斜线', '从底边出来：x 从 z/2 到 z')
    e.line((0, .8), (.4, .4), O, True, 1).t(70, 66, 'x + y = z').cut((.4, .4), (.8, 0), (104, 147, L), (182, 217, R))
    f = base('(3) 求 ' + sub('Z', 'z') + f'，1 ≤ z {LT} 2：斜线', '从右边出来：x 从 z/2 到 1', x1=(218, 186, R))
    f.line((.4, 1), (.7, .7), O, True, 1).t(132, 44, 'x + y = z').cut((.7, .7), (1, .4), (149, 101, L), (221, 138, R))
    return [a, b, c, d, e, f]


def juan02():
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]

    def base(title, cap, y0=135, y1=135, side=130):
        p = Panel(title, cap).poly(sq).t(y0, 216, 'y = 0', M).t(y1, 42, 'y = 1', M)
        return p.t(218, side, 'x = 1').t(52, side, 'x = 0', L)
    a = base(f'区域 0 {LT} x {LT} 1，0 {LT} y {LT} 1', '边长是 1 的正方形')
    b = base('(1) 求 ' + sub('X', 'x') + '：竖线', 'y 从 0 到 1', 100, 100).cut((.6, 0), (.6, 1), (158, 216, R), (158, 42, R))
    c = base('(1) 求 ' + sub('Y', 'y') + '：横线', 'x 从 0 到 1', side=90).cut((0, .4), (1, .4), (50, 145, L), (219, 145, R))
    d = base(f'(2) P{{X + Y {LT} 1}}：深色，竖线', 'y 从 0 到 1 − x；x 从 0 到 1', 90)
    d.poly([(0, 0), (1, 0), (0, 1)], dark=True).t(150, 126, 'x + y = 1').cut((.35, 0), (.35, .65), (120, 216, R), (120, 97, R))
    e = base('(3) 求 ' + sub('Z', 'z') + f'，0 {LT} z {LT} 1：斜线', '从左边进，从底边出：x 从 0 到 z', 110, side=130)
    e.t(118, 140, 'x + y = z').cut((0, .7), (.7, 0), (50, 99, L), (168, 216, R))
    f = base('(3) 求 ' + sub('Z', 'z') + f'，1 ≤ z {LT} 2：斜线', '从上边进，从右边出：x 从 z − 1 到 1', y1=168, side=100)
    f.t(138, 122, 'x + y = z', L).cut((.4, 1), (1, .4), (114, 42, L), (219, 145, R))
    return [a, b, c, d, e, f]


def juan03():
    top = 1.55

    def base(title, cap, y0=112, side=110):
        p = Panel(title, cap, 105).poly([(0, 0), (1, 0), (1, top), (0, top)], stroke=False)
        p.line((0, top), (0, 0)).line((0, 0), (1, 0)).line((1, 0), (1, top))
        return p.t(y0, 216, 'y = 0', M).t(173, side, 'x = 1')
    a = base(f'(1) 区域 0 {LT} x {LT} 1，y &gt; 0', '一条竖条，往上没有尽头').t(52, 110, 'x = 0', L).t(112, 80, '↑ 没有上边', M)
    b = base('(2) P{Y ≤ X}：深色，竖线', 'y 从 0 到 x；x 从 0 到 1', 85, 150)
    b.poly([(0, 0), (1, 0), (1, 1)], dark=True, stroke=False).line((0, 0), (1.3, 1.3)).t(202, 76, 'y = x').cut((.6, 0), (.6, .6), (131, 216, R), (115, 132, L))
    c = base('(3) 求 ' + sub('Z', 'z') + f'，0 {LT} z {LT} 1：斜线', '从底边出来：x 从 0 到 z', 95)
    c.t(106, 150, 'x + y = z').cut((0, .7), (.7, 0), (50, 131, L), (137, 216, R))
    d = base('(3) 求 ' + sub('Z', 'z') + '，z ≥ 1：斜线', '从右边出来：x 从 0 到 1')
    d.t(66, 150, 'x + y = z').cut((0, 1.35), (1, .35), (50, 64, L), (174, 168, R))
    return [a, b, c, d]


def triangle(title, cap, y0=90, lab=(150, 126), x0=130):
    p = Panel(title, cap).poly([(0, 0), (1, 0), (0, 1)]).t(*lab, 'x + y = 1')
    if y0:
        p.t(y0, 216, 'y = 0', M)
    return p.t(52, x0, 'x = 0', L) if x0 else p


def juan04():
    a = triangle('区域 G：x ≥ 0，y ≥ 0，x + y ≤ 1', '面积是 ½，所以密度是 2', 135).t(54, 54, '(0, 1)', L).t(210, 216, '(1, 0)', M).t(105, 165, 'G', M, True)
    b = triangle('(1) 求 ' + sub('X', 'x') + '：竖线', 'y 从 0 到 1 − x（求 E(XY) 也用它，x 再从 0 到 1）')
    b.cut((.35, 0), (.35, .65), (120, 216, R), (120, 97, R))
    c = triangle('(1) 求 ' + sub('Y', 'y') + '：横线', 'x 从 0 到 1 − y', 135, (112, 84), 90).cut((0, .4), (.6, .4), (50, 145, L), (160, 136, R))
    d = triangle('(2) 已知 X = ½：只看这一条线', f'整条长 ½；y {LT} ¼ 的蓝色部分长 ¼，占一半', None, (165, 140))
    d.cut((.5, 0), (.5, .5), (143, 216, R), (143, 116, R)).line((.5, 0), (.5, .25), B, w=7)
    d.t(127, 167, '¼', L).t(125, 130, '½', L).t(128, 216, 'x = ½', L)
    return [a, b, c, d]


def juan05():
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]

    def base(title, cap):
        return Panel(title, cap).poly(sq)
    a = base(f'区域 0 {LT} x {LT} 1，0 {LT} y {LT} 1', '密度是 1，所以概率 = 面积')
    a.t(135, 216, 'y = 0', M).t(135, 42, 'y = 1', M).t(218, 130, 'x = 1').t(52, 130, 'x = 0', L)
    b = base(f'(1) P{{|X − Y| {LT} ½}}：深色带子', '1 − ⅛ − ⅛ = ¾')
    b.poly([(0, 0), (.5, 0), (1, .5), (1, 1), (.5, 1), (0, .5)], dark=True)
    b.t(97, 42, 'y = x + ½', M).t(172, 216, 'y = x − ½', M).t(84, 80, '⅛', M, True).t(187, 180, '⅛', M, True).t(135, 130, '¾', M, True)
    c = base('(2) 最大值 M ≤ z：两个都 ≤ z', '深色正方形边长 z，面积 z²').poly([(0, 0), (.6, 0), (.6, .6), (0, .6)], dark=True)
    c.t(150, 216, 'z', M).t(52, 114, 'z', L).t(210, 216, '1', M).t(52, 54, '1', L)
    d = base('(3) 最小值 N &gt; z：两个都 &gt; z', '深色正方形边长 1 − z，面积 (1 − z)²').poly([(.4, .4), (1, .4), (1, 1), (.4, 1)], dark=True)
    d.line((.4, 0), (.4, .4), G, True, 1).line((0, .4), (.4, .4), G, True, 1)
    d.t(120, 216, 'z', M).t(52, 144, 'z', L).t(210, 216, '1', M).t(52, 54, '1', L)
    return [a, b, c, d]


if __name__ == '__main__':
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'mock-exams')
    for n, fn in enumerate([juan01, juan02, juan03, juan04, juan05], 1):
        write(os.path.join(root, f'模拟卷0{n}', f'模拟卷0{n}-五-整题画面.svg'), fn())
