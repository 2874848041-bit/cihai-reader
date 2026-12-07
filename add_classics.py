#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""增量加入 3 部中国典籍（论语 / 道德经 / 孙子兵法），不动现有 50 本书的数据与译文。

中文用古籍原文（内置 zh，零翻译），英文用古登堡公版英译本，按「篇/章」对齐：
  - 论语     20 篇 = 20 章，每章内每小节一段（英文章节 ↔ 中文小节，共 499 段）
  - 道德经   81 章，每章 1 段
  - 孙子兵法 13 篇，每章 1 段

只写：
  1. data/books_en.json            追加 3 本（章节带内置 zh）
  2. app/books.js                  索引数组追加 3 条（tr = 段落数）
  3. app/chapters/<id>_<n>.js      只写这 3 本的章节文件
"""
import json
import os
import re

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = '/tmp/gut'
DATA = os.path.join(BASE, 'data', 'books_en.json')
BOOKS_JS = os.path.join(BASE, 'app', 'books.js')
CHDIR = os.path.join(BASE, 'app', 'chapters')

IDS = ('analects', 'taote', 'artwar')


def norm_lines(raw):
    return raw.replace('\r\n', '\n').replace('\r', '\n').split('\n')


def flat(text):
    return re.sub(r'\s+', ' ', text).strip()


# ---------------------------------------------------------------- 论语
def parse_analects():
    """20 篇；中文小节 ↔ 英文 CHAP（Legge 把第 5、12 篇的前两小节合为一章，同样合并）。"""
    zh_lines = norm_lines(open(os.path.join(SRC, '23839.txt'), encoding='utf-8', errors='ignore').read())
    heads = [i for i, l in enumerate(zh_lines)
             if re.search(r'第[一二三四五六七八九十]+$', l.strip()) and not re.match(r'^\d', l.strip())]
    assert len(heads) == 20, len(heads)
    end = next(i for i, l in enumerate(zh_lines) if 'END OF THE PROJECT GUTENBERG' in l)

    en_lines = norm_lines(open(os.path.join(SRC, 'analects.txt'), encoding='utf-8', errors='ignore').read())
    bheads = [i for i, l in enumerate(en_lines) if re.match(r'^\s*BOOK [IVXL]+\.', l)]
    assert len(bheads) == 20, len(bheads)
    eend = next(i for i, l in enumerate(en_lines) if 'END OF THE PROJECT GUTENBERG EBOOK' in l)
    cpat = re.compile(r'^\s*(?:CHAPTER|CHAP)\.?\s+[IVXL]+\.?(?:\s|$)', re.I)

    chapters = []
    for k, st in enumerate(heads):
        zend = heads[k + 1] if k + 1 < len(heads) else end
        body = '\n'.join(zh_lines[st + 1:zend]).strip()
        ms = list(re.finditer(r'(\d+)\.\s*', body))
        zsecs = [body[m.end():(ms[i + 1].start() if i + 1 < len(ms) else len(body))]
                 .strip().replace('\n', '') for i, m in enumerate(ms)]
        # Legge 的 CHAP I 含中文前两小节（第 5、12 篇）
        if k in (4, 11):
            assert len(zsecs[0]) < 200 and len(zsecs[1]) < 200
            zsecs = [zsecs[0] + zsecs[1]] + zsecs[2:]

        est = bheads[k]
        een = bheads[k + 1] if k + 1 < len(bheads) else eend
        idx = [i for i in range(est + 1, een) if cpat.match(en_lines[i])]
        esecs = []
        for j, i in enumerate(idx):
            jend = idx[j + 1] if j + 1 < len(idx) else een
            seg = ' '.join(l.strip() for l in en_lines[i:jend])
            seg = re.sub(r'^\s*(?:CHAPTER|CHAP)\.?\s+[IVXL]+\.?\s*', '', seg)
            esecs.append(flat(seg))

        assert len(zsecs) == len(esecs), (k + 1, len(zsecs), len(esecs))
        assert all(zsecs) and all(esecs), k + 1
        chapters.append({'t': zh_lines[st].strip(), 'paras': esecs, 'zh': zsecs})
    return chapters


# ---------------------------------------------------------------- 道德经
def parse_taote():
    """81 章，每章 1 段；英文章号用「空行 + 行首章号」定位。"""
    zh_lines = norm_lines(open(os.path.join(SRC, '7337.txt'), encoding='utf-8', errors='ignore').read())
    heads = [i for i, l in enumerate(zh_lines) if re.fullmatch(r'第[一二三四五六七八九十百]+章', l.strip())]
    assert len(heads) == 81, len(heads)
    zend = next(i for i, l in enumerate(zh_lines) if 'END OF THE PROJECT GUTENBERG' in l)

    en_lines = norm_lines(open(os.path.join(SRC, 'taote.txt'), encoding='utf-8', errors='ignore').read())
    ehs = []
    for i in range(1, len(en_lines)):
        m = re.match(r'^(?:Ch\.\s*)?(\d+)\.(?:\s|$)', en_lines[i])
        if not m or not (1 <= int(m.group(1)) <= 81):
            continue
        j = i - 1
        blanks = 0
        while j >= 0 and not en_lines[j].strip():
            blanks += 1
            j -= 1
        if blanks >= 2 and 50 < i < 1496:
            ehs.append((i, int(m.group(1))))
    assert [n for _, n in ehs] == list(range(1, 82)), [n for _, n in ehs]

    def strip_num(line):
        s = line.strip()
        for _ in range(2):
            s2 = re.sub(r'^(?:Ch\.\s*)?\d+\.\s*', '', s)
            if s2 == s:
                break
            s = s2
        return s.strip()

    chapters = []
    for k, st in enumerate(heads):
        zend_i = heads[k + 1] if k + 1 < len(heads) else zend
        zbody = ''.join(l.strip() for l in zh_lines[st + 1:zend_i] if l.strip())

        ei = ehs[k][0]
        eend = ehs[k + 1][0] if k + 1 < len(ehs) else 1495
        ebody = ' '.join(strip_num(l) for l in en_lines[ei:eend] if l.strip())
        ebody = flat(ebody)
        assert zbody and ebody, k + 1
        chapters.append({'t': zh_lines[st].strip(), 'paras': [ebody], 'zh': [zbody]})
    return chapters


# ---------------------------------------------------------------- 孙子兵法
def parse_artwar():
    """13 篇，每篇 1 段；剔除 Giles 的编者注（方括号块）与前置导言。"""
    zh_lines = norm_lines(open(os.path.join(SRC, '23864.txt'), encoding='utf-8', errors='ignore').read())
    heads = [(i, l.strip()) for i, l in enumerate(zh_lines)
             if re.search(r'第[一二三四五六七八九十]+$', l.strip())]
    assert len(heads) == 13, len(heads)
    zend = next(i for i, l in enumerate(zh_lines) if 'END OF THE PROJECT GUTENBERG' in l)

    en_lines = norm_lines(open(os.path.join(SRC, 'artwar.txt'), encoding='utf-8', errors='ignore').read())
    ehs = [i for i, l in enumerate(en_lines)
           if re.match(r'^Chapter [IVXL]+\.\s+[A-Z][A-Z\u00c0-\u02ff \’\'-]*$', l.strip()) and i > 1600]
    assert len(ehs) == 13, ehs
    eend_all = next(i for i, l in enumerate(en_lines) if 'END OF THE PROJECT GUTENBERG EBOOK' in l)

    def clean_body(lines):
        out, depth = [], 0
        for ln in lines:
            s = ln.strip()
            if re.match(r'^\d+\.', s):       # 新的一节意味着已回到正文
                depth = 0
            if depth == 0 and not s.startswith('['):
                s2 = re.sub(r'\[[^\]]*\]', '', s)
                if s2.strip():
                    out.append(s2.strip())
            for ch in ln:
                if ch == '[':
                    depth += 1
                elif ch == ']' and depth > 0:
                    depth -= 1
        return flat(' '.join(out))

    chapters = []
    for k, (st, title) in enumerate(heads):
        zend_i = heads[k + 1][0] if k + 1 < len(heads) else zend
        zbody = ''.join(re.sub(r'\s+', '', b) for b in re.split(r'\n\s*\n',
                        '\n'.join(zh_lines[st + 1:zend_i])) if b.strip())
        ebody = clean_body(en_lines[ehs[k] + 1:(ehs[k + 1] if k + 1 < len(ehs) else eend_all)])
        assert zbody and ebody, k + 1
        chapters.append({'t': title, 'paras': [ebody], 'zh': [zbody]})
    return chapters


# ---------------------------------------------------------------- 写入
def main():
    books = json.load(open(DATA, encoding='utf-8'))
    if any(b['id'] in IDS for b in books):
        raise SystemExit('典籍已存在，先确认后再运行（本脚本只追加一次）')

    specs = [
        ('analects', '论语', 'The Analects of Confucius', 'Confucius', parse_analects()),
        ('taote', '道德经', 'Tao Te Ching', 'Laozi', parse_taote()),
        ('artwar', '孙子兵法', 'The Art of War', 'Sun Tzu', parse_artwar()),
    ]

    # ---- data/books_en.json（追加）----
    for bid, zh, en, author, chapters in specs:
        books.append({'id': bid, 'zh': zh, 'en': en, 'author': author,
                      'kind': 'novel', 'chapters': chapters})
        npara = sum(len(c['paras']) for c in chapters)
        nword = sum(len(p.split()) for c in chapters for p in c['paras'])
        print('%s %s：%d 章，%d 段，%d 词' % (bid, zh, len(chapters), npara, nword))
    with open(DATA, 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False)

    # ---- app/books.js（索引追加）----
    idx = []
    for bid, zh, en, author, chapters in specs:
        idx.append({'id': bid, 'zh': zh, 'en': en, 'author': author, 'kind': 'novel',
                    'ch': len(chapters),
                    'paras': sum(len(c['paras']) for c in chapters),
                    'words': sum(len(p.split()) for c in chapters for p in c['paras']),
                    'tr': sum(len(c['paras']) for c in chapters),
                    'titles': [c['t'] for c in chapters]})
    s = open(BOOKS_JS, encoding='utf-8').read()
    marker = '];\nwindow.CET4_SHORT='
    i = s.find(marker)
    if i < 0:
        raise SystemExit('books.js 格式不认识')
    s = s[:i] + ''.join(',' + json.dumps(e, ensure_ascii=False) for e in idx) + s[i:]
    open(BOOKS_JS, 'w', encoding='utf-8').write(s)

    # ---- app/chapters/<id>_<n>.js（只写新书）----
    for bid, zh, en, author, chapters in specs:
        for n, c in enumerate(chapters, 1):
            out = os.path.join(CHDIR, '%s_%d.js' % (bid, n))
            with open(out, 'w', encoding='utf-8') as f:
                f.write('window.__CH&&window.__CH(%s,%d,%s);\n' % (
                    json.dumps(bid, ensure_ascii=False), n,
                    json.dumps({'t': c['t'], 'paras': c['paras'], 'zh': c['zh']},
                               ensure_ascii=False)))
    print('已增量写入 data/books_en.json、app/books.js、%d 个新章节文件'
          % sum(len(x[4]) for x in specs))


if __name__ == '__main__':
    main()
