#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建「词海精简版 1.6.7」：完全移除阅读模块的单文件离线 HTML。

从 app/ 源码生成，不修改原版任何文件。
移除内容：
  - 阅读 Tab、书架、书库、阅读器 UI
  - 阅读相关 JS（BOOKS/SHORT/章节加载/阅读进度/译文显示等）
  - 阅读相关的设置卡片（字号/译文开关/页面配色中的阅读页）
保留：背单词全流程、词库点词学习、统计、外观设置。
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
icons = read('icons.js')

# ---------- 1. HTML 结构：去掉阅读 Tab / 阅读容器 / 阅读器 overlay ----------
html = html.replace('<div id="v-read" class="hide"></div>\n', '')
html = re.sub(r'\s*<button data-v="read"[^>]*>.*?</button>', '', html, flags=re.S)
html = html.replace('<div id="reader" class="overlay hide"></div>\n', '')

# ---------- 2. JS：只去掉阅读段（从 /* ==== 阅读 ==== */ 到 var THEMES= 之前） ----------
# 注意：THEMES / applyTheme / 外观函数紧跟在阅读段后面，属于外观系统，必须保留
m_start = re.search(r'/\* =+ 阅读 =+ \*/', html)
if not m_start:
    raise SystemExit('找不到阅读段起始标记')
tail = html[m_start.end():]
m_themes = re.search(r'\nvar THEMES\s*=', tail)
if not m_themes:
    raise SystemExit('找不到 THEMES 定义（阅读段结束边界）')
end_abs = m_start.end() + m_themes.start()
html = html[:m_start.start()] + '\n/* [精简版] 阅读模块已移除 */\n' + html[end_abs:]

# ---------- 3. 处理引用阅读函数的残留 ----------
# PAGES 列表去掉 read
html = html.replace(",['read','阅读页']", '')
# applyPageColors 的 map 去掉 read
html = html.replace(",read:'v-read'", '')
# render() 去掉 read 分支
html = re.sub(r'\n\s*else if\(curView===\'read\'\) renderRead\(\);', '', html)
# 导航点击后的 view 映射：read 分支去掉（若存在）
html = re.sub(r"[\'\"]read[\'\"]\s*:\s*[\'\"]v-read[\'\"]\s*,?", '', html)
# show() 里的视图数组去掉 read（否则切 Tab 时找 v-read 报 null）
html = html.replace("['home','list','read','stat','set']", "['home','list','stat','set']")

# ---------- 4. 版本号与标题 ----------
html = html.replace('<title>四级背单词</title>', '<title>词海精简版</title>')
html = html.replace('<span>四级背单词</span>', '<span>词海精简版</span>')
# 在 head 里加版本标识
html = html.replace('</head>',
                    '<meta name="app-version" content="1.6.7">\n'
                    '<!-- 词海精简版 1.6.7 · 无阅读模块 -->\n</head>')

# ---------- 5. 内联资源（不内联书籍和章节） ----------
for nm, txt in (('icons.js', icons), ('words.js', words), ('sents.js', sents)):
    assert '</script' not in txt.lower(), '%s 含 </script' % nm
for tag in ('<script src="icons.js"></script>',
            '<script src="words.js"></script>',
            '<script src="sents.js"></script>'):
    assert tag in html, '找不到 %s' % tag
html = html.replace('<script src="icons.js"></script>', '<script>\n' + icons + '\n</script>')
html = html.replace('<script src="words.js"></script>', '<script>\n' + words + '\n</script>')
html = html.replace('<script src="sents.js"></script>', '<script>\n' + sents + '\n</script>')

# books.js 不需要：移除 script 标签（阅读模块已删，不会引用）
html = re.sub(r'\s*<script src="books\.js"></script>', '', html)

# 确保没有残留的 books / 章节引用
assert 'window.CET4_BOOKS' not in html, '残留书籍数据引用'
assert 'function openReader' not in html, '残留阅读器函数'
assert 'data-v="read"' not in html, '残留阅读 Tab'

os.makedirs(DIST, exist_ok=True)
out = os.path.join(DIST, '词海精简版-1.6.7.html')
with open(out, 'w', encoding='utf-8') as f:
    f.write(html)

print('已生成:', out)
print('大小: %.2f MB' % (os.path.getsize(out) / 1024 / 1024))
print('残留外链:', len(re.findall(r'src="(?!data:)', html)))
