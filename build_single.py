#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 app/ 下的全部资源合并成一个可完全离线使用的单文件 HTML。

内联内容：words.js / sents.js / books.js
长篇章节：以 <script type="application/json" id="ch_<书id>_<章号>"> 存放，
          阅读器读到哪一章才解析哪一章，避免一次性占用内存。

用法: python3 build_single.py
产出: dist/四级背单词-离线单文件版.html
"""
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(BASE, 'app')
CHDIR = os.path.join(APP, 'chapters')
DIST = os.path.join(BASE, 'dist')


def read(name):
    return open(os.path.join(APP, name), encoding='utf-8').read()


html = read('index.html')
words = read('words.js')
sents = read('sents.js')
books = read('books.js')
icons = read('icons.js')

for nm, txt in (('icons.js', icons), ('words.js', words), ('sents.js', sents), ('books.js', books)):
    assert '</script' not in txt.lower(), '%s 含 </script，无法内联' % nm

for tag in ('<script src="icons.js"></script>',
            '<script src="words.js"></script>',
            '<script src="sents.js"></script>',
            '<script src="books.js"></script>'):
    assert tag in html, 'index.html 里找不到 %s' % tag

html = html.replace('<script src="icons.js"></script>', '<script>\n' + icons + '\n</script>')
html = html.replace('<script src="words.js"></script>', '<script>\n' + words + '\n</script>')
html = html.replace('<script src="sents.js"></script>', '<script>\n' + sents + '\n</script>')
html = html.replace('<script src="books.js"></script>', '<script>\n' + books + '\n</script>')

# 章节：把 window.__CH(id,n,data) 形式还原成纯 JSON
chap_files = sorted(f for f in os.listdir(CHDIR) if f.endswith('.js'))
blocks = []
for f in chap_files:
    src = open(os.path.join(CHDIR, f), encoding='utf-8').read()
    m = re.match(r'window\.__CH&&window\.__CH\((.+)\);\s*$', src, re.S)
    if not m:
        raise SystemExit('章节文件格式不认识：%s' % f)
    key = f[:-3]                      # 例：gatsby_1
    data = m.group(1)
    # data 形如 "gatsby",1,{...}  → 只取第三个参数
    i = data.index(',')
    j = data.index(',', i + 1)
    payload = data[j + 1:]
    assert '</script' not in payload.lower(), '%s 含 </script' % f
    blocks.append('<script type="application/json" id="ch_%s">%s</script>' % (key, payload))

html = html.replace('</body>', '\n'.join(blocks) + '\n</body>')

os.makedirs(DIST, exist_ok=True)
out = os.path.join(DIST, '四级背单词-离线单文件版.html')
with open(out, 'w', encoding='utf-8') as f:
    f.write(html)

print('已生成:', out)
print('大小: %.2f MB' % (os.path.getsize(out) / 1024 / 1024))
print('内联章节数:', len(blocks))
print('残留外链:', len(re.findall(r'src="(?!data:)', html)))
