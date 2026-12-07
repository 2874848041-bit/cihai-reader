#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 /tmp/lucide/*.svg 提取成 app/icons.js。

图标来自 Lucide（ISC 许可，可商用），只保留 24x24 网格里的形状元素，
描边/线帽等表现交给 CSS，由「图标样式」控制。

用法: python3 build_icons.py
"""
import json
import os
import re

SRC = '/tmp/lucide'
BASE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(BASE, 'app')

out = {}
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.svg'):
        continue
    s = open(os.path.join(SRC, f), encoding='utf-8').read()
    s = re.sub(r'<!--.*?-->', '', s, flags=re.S)
    i = s.index('>', s.index('<svg')) + 1
    j = s.rindex('</svg>')
    body = s[i:j]
    # 去掉元素间空白与换行
    body = re.sub(r'\s*\n\s*', '', body).strip()
    # 元素内部的多余空格压成一个
    body = re.sub(r'\s+', ' ', body)
    out[f[:-4]] = body

assert len(out) >= 30, '图标数量异常：%d' % len(out)

js = 'window.ICONS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n'
with open(os.path.join(APP, 'icons.js'), 'w', encoding='utf-8') as fp:
    fp.write(js)

print('已生成 app/icons.js')
print('图标数:', len(out))
print('体积: %.1f KB' % (len(js.encode('utf-8')) / 1024))
print('名称:', ' '.join(sorted(out)))
