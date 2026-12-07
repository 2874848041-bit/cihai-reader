#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 gen/tr_*.txt 里的中文翻译合并进 books.js 与 chapters/*.js。

翻译文件格式：每行一段中文，顺序与英文段落一一对应。
  gen/tr_<bookid>.txt            短篇：整篇一段一行
  gen/tr_<bookid>_<章号>.txt     长篇：每章一个文件

用法：
  python3 merge_tr.py            校验并报告
  python3 merge_tr.py --write    校验通过后写入
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(BASE, 'app')
GEN = os.path.join(BASE, 'gen')
CHDIR = os.path.join(APP, 'chapters')

books = json.load(open(os.path.join(BASE, 'data', 'books_en.json'), encoding='utf-8'))
BY = {b['id']: b for b in books}


def builtin_zh(b, chap=None):
    """典籍内置中文原文（视为已译，merge 写入时保留）。"""
    if b['kind'] == 'short':
        return b.get('zh_paras') or None
    if chap is None:
        return None
    return b['chapters'][chap - 1].get('zh') or None


def read_tr(path):
    """读翻译文件，返回行列表；忽略空行和 # 注释。"""
    out = []
    for ln in open(path, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        out.append(ln)
    return out


def check(name, want, lines):
    """返回问题列表。"""
    bad = []
    if len(lines) != want:
        bad.append('段落数不符：需要 %d，实际 %d' % (want, len(lines)))
    for i, t in enumerate(lines):
        m = re.search(r'[A-Za-z]{6,}', t)
        if m:
            bad.append('第 %d 段疑似残留英文：%s' % (i + 1, m.group(0)))
        # 纯符号行（分隔符、星号等）允许没有汉字
        if re.search(r'[A-Za-z0-9]', t) and not re.search(r'[\u4e00-\u9fff]', t):
            bad.append('第 %d 段没有中文：%s' % (i + 1, t[:30]))
        if len(t) < 1:
            bad.append('第 %d 段过短' % (i + 1))
    return bad


def main():
    write = '--write' in sys.argv
    partial = '--partial' in sys.argv
    problems, done, todo = [], [], []
    short_tr = {}
    chap_tr = {}

    for b in books:
        if b['kind'] == 'short':
            n = len(b['paras'])
            if builtin_zh(b):
                short_tr[b['id']] = builtin_zh(b)
                done.append('%s %s（%d 段，内置原文）' % (b['id'], b['zh'], n))
                continue
            p = os.path.join(GEN, 'tr_%s.txt' % b['id'])
            if not os.path.exists(p):
                todo.append('%s（%s，%d 段）' % (b['id'], b['zh'], n))
                continue
            lines = read_tr(p)
            bad = check(b['id'], n, lines)
            if bad:
                if partial and len(lines) < n and not any('疑似残留英文' in x or '没有中文' in x for x in bad):
                    todo.append('%s（只译 %d/%d 段）' % (b['id'], len(lines), n))
                else:
                    problems.append((b['id'], bad))
            else:
                short_tr[b['id']] = lines
                done.append('%s %s（%d 段）' % (b['id'], b['zh'], n))
        else:
            for ci, c in enumerate(b['chapters'], 1):
                n = len(c['paras'])
                if builtin_zh(b, ci):
                    chap_tr[(b['id'], ci)] = builtin_zh(b, ci)
                    done.append('%s 第%d章（%d 段，内置原文）' % (b['id'], ci, n))
                    continue
                p = os.path.join(GEN, 'tr_%s_%d.txt' % (b['id'], ci))
                if not os.path.exists(p):
                    todo.append('%s 第%d章（%d 段）' % (b['id'], ci, n))
                    continue
                lines = read_tr(p)
                bad = check('%s#%d' % (b['id'], ci), n, lines)
                if bad:
                    if partial and len(lines) < n and not any('疑似残留英文' in x or '没有中文' in x for x in bad):
                        todo.append('%s 第%d章（只译 %d/%d 段）' % (b['id'], ci, len(lines), n))
                    else:
                        problems.append(('%s#%d' % (b['id'], ci), bad))
                else:
                    chap_tr[(b['id'], ci)] = lines
                    done.append('%s 第%d章（%d 段）' % (b['id'], ci, n))

    print('== 已翻译 ==')
    for d in done:
        print('  ✅', d)
    print('== 待翻译 %d 项 ==' % len(todo))
    for t in todo[:40]:
        print('  ⬜', t)
    if len(todo) > 40:
        print('  … 另有 %d 项' % (len(todo) - 40))

    if problems:
        print('\n== 有问题 ==')
        for pid, bad in problems:
            print('  ❌', pid)
            for x in bad[:6]:
                print('     ', x)

    if not write:
        print('\n（加 --write 才会写入）')
        return
    if problems:
        print('\n有问题，未写入')
        return

    # ---- 写入 books.js ----
    idx = []
    for b in books:
        if b['kind'] == 'short':
            nw = sum(len(p.split()) for p in b['paras'])
            ntr = len(short_tr.get(b['id'], []))
            idx.append({'id': b['id'], 'zh': b['zh'], 'en': b['en'], 'author': b['author'],
                        'kind': 'short', 'ch': 1, 'paras': len(b['paras']), 'words': nw,
                        'tr': ntr})
        else:
            nw = sum(len(p.split()) for c in b['chapters'] for p in c['paras'])
            ntr = sum(len(chap_tr.get((b['id'], ci), []))
                      for ci in range(1, len(b['chapters']) + 1))
            idx.append({'id': b['id'], 'zh': b['zh'], 'en': b['en'], 'author': b['author'],
                        'kind': 'novel', 'ch': len(b['chapters']),
                        'paras': sum(len(c['paras']) for c in b['chapters']), 'words': nw,
                        'tr': ntr,
                        'titles': [c['t'] for c in b['chapters']]})
    short_data = {}
    for b in books:
        if b['kind'] == 'short':
            short_data[b['id']] = {'paras': b['paras'],
                                   'zh': builtin_zh(b) or short_tr.get(b['id'], [])}
    with open(os.path.join(APP, 'books.js'), 'w', encoding='utf-8') as f:
        f.write('window.CET4_BOOKS=' + json.dumps(idx, ensure_ascii=False) + ';\n')
        f.write('window.CET4_SHORT=' + json.dumps(short_data, ensure_ascii=False) + ';\n')

    # ---- 写入章节 ----
    n = 0
    for b in books:
        if b['kind'] != 'novel':
            continue
        for ci, c in enumerate(b['chapters'], 1):
            data = {'t': c['t'], 'paras': c['paras'],
                    'zh': builtin_zh(b, ci) or chap_tr.get((b['id'], ci), [])}
            with open(os.path.join(CHDIR, '%s_%d.js' % (b['id'], ci)), 'w',
                      encoding='utf-8') as f:
                f.write('window.__CH&&window.__CH(%s,%d,%s);\n' % (
                    json.dumps(b['id'], ensure_ascii=False), ci,
                    json.dumps(data, ensure_ascii=False)))
            n += 1
    print('\n已写入 books.js 与 %d 个章节文件' % n)


if __name__ == '__main__':
    main()
