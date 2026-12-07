#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""翻译流水线工具。

任务单元：
  短篇   <bookid>              → gen/tr_<bookid>.txt
  长篇   <bookid> <章号>        → gen/tr_<bookid>_<章号>.txt
文件格式：每行一段中文，顺序与英文段落一一对应；# 开头为注释行。

命令：
  python3 tr_tool.py list                      待翻译任务 + 段数
  python3 tr_tool.py dump <id> [chap] [a-b]    打印英文段落（带序号）
  python3 tr_tool.py append <id> [chap] <file> 校验并追加一批译文
  python3 tr_tool.py check <id> [chap]         校验整个任务是否完成
  python3 tr_tool.py status                    总体进度
"""
import json
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(BASE, 'gen')
os.makedirs(GEN, exist_ok=True)

BOOKS = json.load(open(os.path.join(BASE, 'data', 'books_en.json'), encoding='utf-8'))
BY = {b['id']: b for b in BOOKS}


def unit_paras(bid, chap=None):
    """返回 (英文段落列表, 目标文件路径)"""
    b = BY[bid]
    if b['kind'] == 'short':
        return b['paras'], os.path.join(GEN, 'tr_%s.txt' % bid)
    if chap is None:
        raise SystemExit('长篇需要章号')
    c = b['chapters'][chap - 1]
    return c['paras'], os.path.join(GEN, 'tr_%s_%d.txt' % (bid, chap))


def builtin_zh(b, chap=None):
    """典籍内置中文原文（视为已译，不再需要 gen/tr_*.txt）。"""
    if b['kind'] == 'short':
        return b.get('zh_paras') or None
    if chap is None:
        return None
    return b['chapters'][chap - 1].get('zh') or None


def tr_path(bid, chap=None):
    return unit_paras(bid, chap)[1]


def read_tr(path):
    out = []
    if not os.path.exists(path):
        return out
    for ln in open(path, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        out.append(ln)
    return out


def bad_line(t):
    """返回问题描述，None 表示合格"""
    if len(t) < 1:
        return '空行'
    m = re.search(r'[A-Za-z]{6,}', t)
    if m:
        return '疑似残留英文：%s' % m.group(0)
    # 纯符号行（分隔符、星号等）允许没有汉字
    if re.search(r'[A-Za-z0-9]', t) and not re.search(r'[\u4e00-\u9fff]', t):
        return '没有中文'
    if re.search(r'[\u4e00-\u9fff]', t) and len(t) < 2:
        return '过短'
    return None


def cmd_list():
    todo, done = [], []
    for b in BOOKS:
        if b['kind'] == 'short':
            n = len(b['paras'])
            if builtin_zh(b):
                done.append((b['id'], 1, n, n, b['zh'] + '（内置原文）'))
                continue
            have = len(read_tr(tr_path(b['id'])))
            (done if have == n else todo).append(
                ('%s' % b['id'], 1, n, have, b['zh']))
        else:
            for ci, c in enumerate(b['chapters'], 1):
                n = len(c['paras'])
                if builtin_zh(b, ci):
                    done.append((b['id'], ci, n, n, c['t'][:40] + '（内置原文）'))
                    continue
                have = len(read_tr(tr_path(b['id'], ci)))
                (done if have == n else todo).append(
                    ('%s' % b['id'], ci, n, have, c['t'][:40]))
    print('== 待翻译 %d 项 ==' % len(todo))
    for t in todo:
        print('  ⬜ %-16s 第%-3s 段数 %-5d 已译 %-5d %s' % (t[0], t[1], t[2], t[3], t[4]))
    print('== 已完成 %d 项 ==' % len(done))
    for t in done:
        print('  ✅ %-16s 第%-3s 段数 %d' % (t[0], t[1], t[2]))


def cmd_dump(bid, chap, rng):
    paras, _ = unit_paras(bid, chap)
    have = len(read_tr(tr_path(bid, chap)))
    a, b = (1, len(paras)) if not rng else rng
    a = max(1, a)
    b = min(len(paras), b)
    print('# %s%s  总 %d 段  已译 %d 段  本次 %d-%d' % (
        bid, '' if chap is None else ' 第%d章' % chap, len(paras), have, a, b))
    for i in range(a, b + 1):
        print('%d| %s' % (i, paras[i - 1]))


def cmd_append(bid, chap, fpath):
    paras, target = unit_paras(bid, chap)
    lines = []
    for ln in open(fpath, encoding='utf-8'):
        ln = ln.strip()
        if not ln or ln.startswith('#'):
            continue
        lines.append(ln)
    have = len(read_tr(target))
    # 译文文件首行可写 #RANGE a-b 声明对应段落
    rng = None
    for ln in open(fpath, encoding='utf-8'):
        m = re.match(r'\s*#\s*RANGE\s+(\d+)\s*-\s*(\d+)', ln)
        if m:
            rng = (int(m.group(1)), int(m.group(2)))
        break
    if rng:
        want = rng[1] - rng[0] + 1
        if rng[0] != have + 1:
            print('❌ 顺序错误：已有 %d 段，本批应从第 %d 段开始（你声明的是 %d）'
                  % (have, have + 1, rng[0]))
            return 1
    else:
        want = len(lines)
    if len(lines) != want:
        print('❌ 行数不符：声明 %d 段，实际 %d 行' % (want, len(lines)))
        return 1
    bad = []
    for i, t in enumerate(lines):
        e = bad_line(t)
        if e:
            bad.append('第 %d 行 %s：%s' % (have + i + 1, e, t[:40]))
    if bad:
        print('❌ 有问题：')
        for x in bad[:10]:
            print('   ', x)
        return 1
    with open(target, 'a', encoding='utf-8') as f:
        for t in lines:
            f.write(t + '\n')
    print('✅ 已追加 %d 段（%s%s 现在 %d/%d）' % (
        len(lines), bid, '' if chap is None else ' 第%d章' % chap,
        have + len(lines), len(paras)))
    return 0


def cmd_check(bid, chap):
    paras, target = unit_paras(bid, chap)
    if builtin_zh(BY[bid], chap):
        print('✅ 内置原文：%d 段全部合格' % len(paras))
        return 0
    lines = read_tr(target)
    if len(lines) != len(paras):
        print('⬜ 未完成：%d/%d 段' % (len(lines), len(paras)))
        return 1
    bad = []
    for i, t in enumerate(lines):
        e = bad_line(t)
        if e:
            bad.append('第 %d 段 %s：%s' % (i + 1, e, t[:40]))
    if bad:
        print('❌ 有问题：')
        for x in bad[:10]:
            print('   ', x)
        return 1
    print('✅ 完成：%d 段全部合格' % len(lines))
    return 0


def cmd_status():
    tp = th = 0
    for b in BOOKS:
        if b['kind'] == 'short':
            units = [(None, b['paras'])]
        else:
            units = [(ci, c['paras']) for ci, c in enumerate(b['chapters'], 1)]
        for ci, paras in units:
            tp += len(paras)
            if builtin_zh(b, ci):
                th += len(paras)
            else:
                th += len(read_tr(tr_path(b['id'], ci)))
    print('总段落 %d  已译 %d  剩余 %d  进度 %.1f%%'
          % (tp, th, tp - th, 100.0 * th / tp if tp else 0))


def main():
    a = sys.argv[1:]
    if not a:
        print(__doc__)
        return
    cmd = a[0]
    if cmd == 'list':
        cmd_list()
    elif cmd == 'status':
        cmd_status()
    elif cmd == 'dump':
        bid = a[1]
        chap = None
        rng = None
        for x in a[2:]:
            if re.match(r'^\d+-\d+$', x):
                p = x.split('-')
                rng = (int(p[0]), int(p[1]))
            else:
                chap = int(x)
        cmd_dump(bid, chap, rng)
    elif cmd == 'append':
        bid = a[1]
        chap = None
        fpath = None
        for x in a[2:]:
            if re.match(r'^\d+$', x):
                chap = int(x)
            else:
                fpath = x
        sys.exit(cmd_append(bid, chap, fpath))
    elif cmd == 'check':
        bid = a[1]
        chap = int(a[2]) if len(a) > 2 else None
        sys.exit(cmd_check(bid, chap))
    else:
        print(__doc__)


if __name__ == '__main__':
    main()
