#!/usr/bin/env python3
"""Draws the site background: a seamless tile of small maths drawings (TikZ), labels in real LaTeX as outlines.

    python3 tools/build_background.py OUT.svg [--color=#b85400] [--opacity=0.13] [--set=booklet|full]

booklet: only what has been released in the booklet (up to Taylor). full: the whole course, with integrals.
A new chapter: add a drawing to DRAW and put its name in the set. Needs xelatex/pdflatex and pdftocairo.
"""
import os, re, subprocess, sys, tempfile

T = 20.0          # tile side in cm
PX = 780          # tile side on the page

AX = r'\draw[ax,->](%s,0)--(%s,0);\draw[ax,->](0,%s)--(0,%s);'
def ax(x0, x1, y0, y1): return AX % (x0, x1, y0, y1)

DRAW = {
 'seq': ax(-.3, 4.1, -.3, 2.8) + r'''
   \fill[soft](0,1.15) rectangle (3.9,1.85);\draw[dsh](0,1.15)--(3.9,1.15)(0,1.85)--(3.9,1.85);\draw[thin2](0,1.5)--(3.9,1.5);
   \foreach \n in {1,...,12}{\fill({.3*\n},{1.5+((-1)^\n)*1.25/(\n^.95)}) circle(.055);}
   \node[l]at(-.28,1.5){$L$};\draw[thin2,<->](4.05,1.5)--node[r]{$\varepsilon$}(4.05,1.85);''',
 'squeeze': ax(-2.1, 2.1, -1.5, 1.6) + r'''
   \draw[thin2]plot[domain=-1.95:1.95,samples=40](\x,{.36*\x*\x});\draw[thin2]plot[domain=-1.95:1.95,samples=40](\x,{-.36*\x*\x});
   \draw[curve]plot[domain=.13:1.95,samples=170](\x,{.36*\x*\x*sin(deg(5/\x))});
   \draw[curve]plot[domain=-1.95:-.13,samples=170](\x,{.36*\x*\x*sin(deg(5/\x))});''',
 'jump': ax(-.3, 4, -.3, 2.8) + r'''
   \draw[curve]plot[domain=.1:1.9,samples=30](\x,{.5+.25*\x*\x*.6});\draw[curve]plot[domain=1.98:3.8,samples=30](\x,{2.35-.18*(\x-1.9)^2});
   \draw[dsh](1.9,0)--(1.9,2.3);\fill(1.9,1.04)circle(.075);\draw[fill=white](1.9,2.35)circle(.075);\node[b]at(1.9,-.05){$x_0$};''',
 'ivt': ax(-.3, 4.1, -1.4, 1.7) + r'''
   \draw[curve]plot[smooth]coordinates{(.4,-1.1)(1,-.85)(1.7,-.2)(2.3,.55)(3,.75)(3.7,1.35)};
   \draw[dsh](.4,-1.1)--(.4,0)(3.7,1.35)--(3.7,0);\fill(.4,-1.1)circle(.06)(3.7,1.35)circle(.06)(1.86,0)circle(.075);
   \node[t]at(.4,.05){$a$};\node[b]at(3.7,-.05){$b$};\node[b]at(2,-.05){$c$};''',
 'tangent': ax(-.4, 4, -.3, 3) + r'''
   \draw[curve]plot[domain=.05:3.45,samples=40](\x,{.35+.21*\x*\x});
   \draw[thin2](.85,.224)--(3.7,2.618);\draw[thin2,opacity=.6](1.2,.317)--(3.5,2.828);\fill(3.2,2.5)circle(.05);
   \fill(2,1.19)circle(.075);\draw[dsh](2,1.19)--(2,0);\node[b]at(2,-.05){$x_0$};''',
 'mvt': ax(-.3, 4.1, -.3, 2.9) + r'''
   \draw[curve]plot[domain=.4:3.7,samples=50](\x,{.5+1.5*sqrt(\x-.4)-.12*(\x-.4)});
   \draw[thin2](.4,.5)--(3.7,2.83);\draw[thin2](.3,1.111)--(2.5,2.664);
   \fill(.4,.5)circle(.06)(3.7,2.83)circle(.06)(1.224,1.763)circle(.075);\draw[dsh](1.224,1.763)--(1.224,0)(3.7,2.83)--(3.7,0);
   \node[b]at(.4,-.05){$a$};\node[b]at(1.2,-.05){$c$};\node[b]at(3.7,-.05){$b$};''',
 'taylor': ax(-2.2, 2.2, -1.5, 1.6) + r'''
   \begin{scope}\clip(-2.2,-1.45)rectangle(2.2,1.45);
   \draw[curve]plot[domain=-2.15:2.15,samples=70](\x,{.85*sin(deg(1.9*\x))});
   \draw[thin2]plot[domain=-.9:.9](\x,{.85*1.9*\x});
   \draw[thin2]plot[domain=-1.6:1.6,samples=40](\x,{.85*(1.9*\x-(1.9*\x)^3/6)});
   \draw[thin2]plot[domain=-2:2,samples=50](\x,{.85*(1.9*\x-(1.9*\x)^3/6+(1.9*\x)^5/120)});\end{scope}
   \fill(0,0)circle(.07);''',
 'extrema': ax(-2.1, 2.2, -1.5, 1.7) + r'''
   \draw[curve]plot[domain=-1.92:1.92,samples=60](\x,{.55*(\x*\x*\x-3*\x)});
   \draw[thin2](-1.65,1.1)--(-.35,1.1)(.35,-1.1)--(1.65,-1.1);\fill(-1,1.1)circle(.07)(1,-1.1)circle(.07);
   \draw[dsh](-1,1.1)--(-1,0)(1,-1.1)--(1,0);''',
 'circle': r'''\draw[ax,->](-1.7,0)--(1.9,0);\draw[ax,->](0,-1.7)--(0,1.9);\draw[curve](0,0)circle(1.4);
   \fill[soft](0,0)--(1.4,0)arc(0:42:1.4)--cycle;\draw[thin2](0,0)--(42:1.4);\draw[thin2](42:1.4)--({1.4*cos(42)},0);
   \draw[thin2](1.4,0)--(1.4,1.26)--(0,0);\fill(42:1.4)circle(.06);\node at(21:.62){$x$};''',
 'inverse': ax(-1.7, 2.3, -1.7, 2.3) + r'''
   \draw[dsh](-1.5,-1.5)--(2.1,2.1);\draw[curve]plot[domain=-1.6:.78,samples=30](\x,{exp(\x)});
   \draw[curve]plot[domain=.2:2.2,samples=40](\x,{ln(\x)});\node at(.35,2.15){$e^x$};\node at(2.1,.4){$\ln(x)$};''',
 'cobweb': ax(-.3, 3.3, -.3, 3.1) + r'''
   \draw[dsh](0,0)--(3,3);\draw[curve]plot[domain=0:3.1,samples=50](\x,{sqrt(2.3*\x+.25)});
   \draw[thin2](.25,0)--(.25,.908)--(.908,.908)--(.908,1.53)--(1.53,1.53)--(1.53,1.942)--(1.942,1.942)--(1.942,2.172)--(2.172,2.172);
   \fill(2.404,2.404)circle(.07);\node[b]at(.25,-.05){$a_1$};''',
 'hyperbola': ax(-1.9, 2.1, -1.8, 1.9) + r'''
   \draw[curve]plot[domain=.2:1.9,samples=50](\x,{.36/\x});\draw[curve]plot[domain=-1.8:-.21,samples=50](\x,{.36/\x});''',
 'riemann': ax(-.3, 4.1, -.3, 2.8) + r'''
   \foreach \k in {0,...,6}{\pgfmathsetmacro\a{.4+.45*\k}\pgfmathsetmacro\h{1.35+.75*sin(deg(1.5*(\a+.225)))+.12*\a}
     \filldraw[fill opacity=.22,line width=.35pt](\a,0)rectangle(\a+.45,\h);}
   \draw[curve]plot[domain=.2:3.8,samples=50](\x,{1.35+.75*sin(deg(1.5*\x))+.12*\x});
   \node[b]at(.4,-.05){$a$};\node[b]at(3.55,-.05){$b$};''',
 'area': ax(-.3, 4.1, -.3, 2.8) + r'''
   \fill[soft](.7,0)--plot[domain=.7:2.7,samples=30](\x,{.6+1.6*sin(deg(.75*\x))})--(2.7,0)--cycle;
   \draw[curve]plot[domain=.1:3.8,samples=50](\x,{.6+1.6*sin(deg(.75*\x))});
   \draw[thin2](.7,0)--(.7,1.4)(2.7,0)--(2.7,2.04);\node[b]at(.7,-.05){$a$};\node[b]at(2.7,-.05){$x$};\node at(1.7,.75){$F(x)$};''',
 'improper': ax(-.3, 4.2, -.3, 2.7) + r'''
   \fill[soft](.9,0)--plot[domain=.9:4,samples=40](\x,{1.5/(\x*\x)})--(4,0)--cycle;
   \draw[curve]plot[domain=.77:4,samples=50](\x,{1.5/(\x*\x)});\draw[thin2](.9,0)--(.9,1.85);
   \node[b]at(.9,-.05){$1$};\node[b]at(3.75,-.05){$\infty$};''',
}
F = {   # formulas
 'sinx': r'\lim\limits_{x\to0}\frac{\sin(x)}{x}=1', 'e': r'\left(1+\tfrac1n\right)^{n}\to e',
 'der': r"f'(x_0)=\lim\limits_{h\to0}\frac{f(x_0+h)-f(x_0)}{h}", 'eps': r'0<|x-x_0|<\delta',
 'tay': r'e^x=1+x+\frac{x^2}{2!}+\cdots', 'mvtf': r"f'(c)=\frac{f(b)-f(a)}{b-a}",
 'ftc': r"\int_a^b\!f(x)\,dx=F(b)-F(a)", 'parts': r"\int\!u\,v'\,dx=uv-\int\!u'v\,dx", 'chain': r"(f\circ g)'=f'(g)\cdot g'",
}
# four columns, each from top to bottom; every other column is shifted so that no straight rows appear
SETS = {
 'booklet': [['seq', '!sinx', 'tangent', 'squeeze', '!mvtf'], ['cobweb', 'taylor', '!e', 'jump', '!chain'],
             ['circle', '!eps', 'mvt', 'inverse', '!tay'], ['ivt', 'extrema', '!der', 'hyperbola']],
 'full': [['seq', '!sinx', 'tangent', 'riemann', '!mvtf'], ['improper', 'taylor', '!ftc', 'jump', '!e'],
          ['circle', '!eps', 'area', 'mvt', '!tay'], ['ivt', 'extrema', '!parts', 'cobweb', '!der']],
}
BOX = {'squeeze': (0, 0), 'taylor': (0, 0), 'extrema': (0, 0), 'circle': (0, 0), 'hyperbola': (0, 0), 'inverse': (.3, .3),
       'ivt': (1.9, .1), 'cobweb': (1.5, 1.4)}      # centre of a drawing in its own coordinates; default (1.9, 1.25)
TILT = [-4, 3, 5, -3, 2, -5, 4]

def picture(name):
    out, n = [], 0
    for c, col in enumerate(SETS[name]):
        h = [2.3 if k[0] == '!' else 4.4 for k in col]
        gap = (T - sum(h)) / len(h); y = [0, 2.6, 1.1, 3.7][c]
        for k, hh in zip(col, h):
            cx, cy = 2.5 + 5 * c, T - (y + hh / 2); y += hh + gap
            r = TILT[n % len(TILT)]; n += 1
            if k[0] == '!': body = r'\node[scale=1.2]{$%s$};' % F[k[1:]]
            else: bx, by = BOX.get(k, (1.9, 1.25)); body = r'\begin{scope}[shift={(%s,%s)}]%s\end{scope}' % (-bx, -by, DRAW[k])
            for dx in (-T, 0, T):
                for dy in (-T, 0, T):       # copies for what crosses the edge of the tile
                    if -2.6 < cx + dx < T + 2.6 and -2.6 < cy + dy < T + 2.6:
                        out.append(r'\begin{scope}[shift={(%s,%s)},rotate=%s,transform shape]%s\end{scope}' % (cx + dx, cy + dy, r, body))
    return '\n'.join(out)

TEX = r'''\documentclass{article}\usepackage[paperwidth=%(T)scm,paperheight=%(T)scm,margin=0cm]{geometry}\usepackage{amsmath,amssymb,tikz}
\pagestyle{empty}\parindent0pt\topskip0pt\begin{document}\begin{tikzpicture}[remember picture,overlay,shift={(current page.south west)},line cap=round,line join=round,
>=stealth,ax/.style={line width=.6pt},curve/.style={line width=1.5pt},thin2/.style={line width=.75pt},dsh/.style={line width=.65pt,dash pattern=on 2.5pt off 2.5pt},
soft/.style={fill opacity=.22},l/.style={left,inner sep=1pt},r/.style={right,inner sep=2pt},b/.style={below,inner sep=2pt},t/.style={above,inner sep=2pt}]
%(P)s\end{tikzpicture}\end{document}'''

def main():
    opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--')); out = [a for a in sys.argv[1:] if a[:2] != '--'][0]
    color, opacity = opt.get('color', '#b85400'), opt.get('opacity', '0.16')
    with tempfile.TemporaryDirectory() as d:
        open(d + '/b.tex', 'w').write(TEX % {'T': T, 'P': picture(opt.get('set', 'booklet'))})
        for _ in 1, 2:
            r = subprocess.run(['pdflatex', '-interaction=nonstopmode', '-halt-on-error', 'b.tex'], cwd=d, capture_output=True, text=True)
            if r.returncode: raise SystemExit(r.stdout[-1500:])
        subprocess.run(['pdftocairo', '-svg', 'b.pdf', 'b.svg'], cwd=d, check=True); s = open(d + '/b.svg', encoding='utf8').read()
    body = s[s.index('>', s.index('<svg')) + 1:s.rindex('</svg>')]; vb = re.search(r'viewBox="([^"]+)"', s).group(1)
    body = re.sub(r'rgb\(0%, 0%, 0%\)', color, body)
    body = re.sub(r'(?<![#\w])-?\d+\.\d{2,}', lambda m: ('%.2f' % float(m.group())).rstrip('0').rstrip('.'), body)   # smaller file
    body = re.sub(r'\n\s*', '\n', body)
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{PX}" height="{PX}" viewBox="{vb}">\n<g opacity="{opacity}">{body}</g>\n</svg>\n'
    open(out, 'w', encoding='utf8').write(svg); print(out, len(svg) // 1024, 'KB')
main()
