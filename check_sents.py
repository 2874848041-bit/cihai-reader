#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验并合并例句文件 gen/sentNN.txt -> app/sents.js

格式：每行  word|英文例句|中文翻译
规则：
  - 核心词（c=1）需要 2 条，非核心词（c=0）需要 1 条
  - 英文里必须包含该单词（大小写不敏感，允许常见变形）
  - 中文必须含中文字符，且不能与英文相同
  - 英文长度 3~25 个词；中文长度 2~40 字
  - 同一单词的例句不得重复；全局不得出现完全相同的英文句
"""
import json, os, re, sys, glob

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')
G = os.path.join(HERE, 'gen')

words = json.load(open(os.path.join(D, 'words.json'), encoding='utf-8'))
need = {w['w']: w for w in words if not w['s']}
want = {k: (2 if v['c'] else 1) for k, v in need.items()}

CJK = re.compile(r'[\u4e00-\u9fff]')

IRREG = {
    'arise': ['arose', 'arisen'], 'withdraw': ['withdrew', 'withdrawn'],
    'become': ['became', 'become'], 'begin': ['began', 'begun'],
    'break': ['broke', 'broken'], 'bring': ['brought'], 'build': ['built'],
    'buy': ['bought'], 'catch': ['caught'], 'choose': ['chose', 'chosen'],
    'come': ['came', 'come'], 'cost': ['cost'], 'cut': ['cut'],
    'deal': ['dealt'], 'do': ['did', 'done'], 'draw': ['drew', 'drawn'],
    'drink': ['drank', 'drunk'], 'drive': ['drove', 'driven'],
    'eat': ['ate', 'eaten'], 'fall': ['fell', 'fallen'], 'feel': ['felt'],
    'find': ['found'], 'forget': ['forgot', 'forgotten'], 'get': ['got', 'gotten'],
    'give': ['gave', 'given'], 'go': ['went', 'gone'], 'grow': ['grew', 'grown'],
    'have': ['had', 'has'], 'hear': ['heard'], 'hide': ['hid', 'hidden'],
    'hold': ['held'], 'hurt': ['hurt'], 'keep': ['kept'], 'know': ['knew', 'known'],
    'lead': ['led'], 'leave': ['left'], 'lend': ['lent'], 'let': ['let'],
    'lose': ['lost'], 'make': ['made'], 'mean': ['meant'], 'meet': ['met'],
    'pay': ['paid'], 'put': ['put'], 'read': ['read'], 'ride': ['rode', 'ridden'],
    'ring': ['rang', 'rung'], 'rise': ['rose', 'risen'], 'run': ['ran', 'run'],
    'say': ['said'], 'see': ['saw', 'seen'], 'seek': ['sought'], 'sell': ['sold'],
    'send': ['sent'], 'set': ['set'], 'shake': ['shook', 'shaken'],
    'shine': ['shone', 'shined'], 'show': ['showed', 'shown'], 'shut': ['shut'],
    'sing': ['sang', 'sung'], 'sit': ['sat'], 'sleep': ['slept'],
    'speak': ['spoke', 'spoken'], 'spend': ['spent'], 'spread': ['spread'],
    'stand': ['stood'], 'steal': ['stole', 'stolen'], 'stick': ['stuck'],
    'strike': ['struck'], 'swim': ['swam', 'swum'], 'take': ['took', 'taken'],
    'teach': ['taught'], 'tear': ['tore', 'torn'], 'tell': ['told'],
    'think': ['thought'], 'throw': ['threw', 'thrown'], 'understand': ['understood'],
    'wake': ['woke', 'woken'], 'wear': ['wore', 'worn'], 'win': ['won'],
    'write': ['wrote', 'written'], 'bear': ['bore', 'borne'], 'beat': ['beat', 'beaten'],
    'bend': ['bent'], 'bite': ['bit', 'bitten'], 'blow': ['blew', 'blown'],
    'burn': ['burnt', 'burned'], 'dig': ['dug'], 'feed': ['fed'], 'fight': ['fought'],
    'fly': ['flew', 'flown'], 'freeze': ['froze', 'frozen'], 'hang': ['hung'],
    'lie': ['lay', 'lain'], 'light': ['lit', 'lighted'], 'quit': ['quit'],
    'shoot': ['shot'], 'sink': ['sank', 'sunk'], 'split': ['split'],
    'swear': ['swore', 'sworn'], 'sweep': ['swept'], 'weave': ['wove', 'woven'],
    'wet': ['wet'], 'wind': ['wound'], 'kneel': ['knelt'], 'leap': ['leapt', 'leaped'], 'weep': ['wept'], 'mosquito': ['mosquitoes'], 'undo': ['undid', 'undone'], 'corresponding': ['correspondingly'], 'sting': ['stung'], 'mislead': ['misled'], 'overtake': ['overtook', 'overtaken'], 'spit': ['spat'], 'shrink': ['shrank', 'shrunk'], 'creep': ['crept'], 'grind': ['ground'], 'spin': ['spun'], 'bleed': ['bled'],
    'blow': ['blew', 'blown'], 'bind': ['bound'], 'cast': ['cast'],
    'forecast': ['forecast'], 'overcome': ['overcame'], 'undergo': ['underwent'],
    'undertake': ['undertook', 'undertaken'], 'broadcast': ['broadcast'],
    'forgive': ['forgave', 'forgiven'], 'forbid': ['forbade', 'forbidden'],
    'mistake': ['mistook', 'mistaken'], 'rebuild': ['rebuilt'],
    'redo': ['redid', 'redone'], 'retell': ['retold'], 'rewrite': ['rewrote', 'rewritten'],
}

def forms(w):
    """该单词在例句中可能出现的常见变形"""
    f = {w, w + "'s", w + "'"}
    if w in IRREG:
        f |= set(IRREG[w])
    V = 'aeiou'
    if w.endswith('e'):
        f |= {w + 'd', w + 's', w + 'r', w + 'st', w[:-1] + 'ing'}
    elif w.endswith('y') and len(w) > 2 and w[-2] not in V:
        f |= {w[:-1] + 'ies', w[:-1] + 'ied', w + 'ing', w + 's'}
    elif w.endswith(('s', 'x', 'z', 'ch', 'sh')):
        f |= {w + 'es', w + 'ed', w + 'ing'}
    else:
        f |= {w + 's', w + 'ed', w + 'ing', w + 'r', w + 'est'}
    # 重读闭音节：双写末尾辅音（occur->occurred, refer->referred, commit->committed）
    # 注意 qu 中的 u 视为辅音的一部分（equip->equipped）
    def is_cons(c):
        return c not in V
    prev3 = w[-3] if len(w) >= 3 else ''
    qu = len(w) >= 4 and w[-3] == 'u' and w[-4] == 'q'
    if len(w) >= 3 and is_cons(w[-1]) and w[-2] in V and (is_cons(prev3) or qu):
        f |= {w + w[-1] + 'ed', w + w[-1] + 'ing', w + w[-1] + 'er', w + w[-1] + 'est'}
    if len(w) > 3 and w[-1] == w[-2]:
        f |= {w[:-1] + 'ing', w[:-1] + 'ed'}
    return f

FORMS = {w: forms(w) for w in need}

def has_word(en, w):
    low = en.lower()
    toks = re.findall(r"[a-z']+", low)
    if any(t in FORMS[w] for t in toks):
        return True
    if any(t.rstrip("'s") in FORMS[w] for t in toks):
        return True
    if '-' in w and w in low:
        return True
    return False

sents = {w: [] for w in need}
seen_global = set()
problems = []

files = sorted(glob.glob(os.path.join(G, 'sent*.txt')))
for path in files:
    with open(path, encoding='utf-8') as f:
        for ln, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith('#'):
                continue
            parts = line.split('|')
            if len(parts) != 3:
                problems.append(f'{os.path.basename(path)}:{ln} 字段数不对 -> {line[:60]}')
                continue
            w, en, zh = [p.strip() for p in parts]
            tag = f'{os.path.basename(path)}:{ln} [{w}]'
            if w not in need:
                problems.append(f'{tag} 不在需背词表里')
                continue
            if not has_word(en, w):
                problems.append(f'{tag} 英文里没有该词 -> {en[:50]}')
                continue
            if not CJK.search(zh):
                problems.append(f'{tag} 中文里没有汉字 -> {zh[:30]}')
                continue
            nw = len(re.findall(r"[A-Za-z']+", en))
            if nw < 3 or nw > 25:
                problems.append(f'{tag} 英文长度异常({nw}词) -> {en[:50]}')
                continue
            if len(zh) < 2 or len(zh) > 40:
                problems.append(f'{tag} 中文长度异常({len(zh)}字) -> {zh[:30]}')
                continue
            key = en.lower()
            if key in seen_global:
                problems.append(f'{tag} 英文句重复 -> {en[:50]}')
                continue
            if any(key == e.lower() for e, _ in sents[w]):
                problems.append(f'{tag} 该词例句重复')
                continue
            seen_global.add(key)
            sents[w].append((en, zh))

missing = {w: want[w] - len(sents[w]) for w in need if len(sents[w]) < want[w]}
over = {w: len(sents[w]) - want[w] for w in need if len(sents[w]) > want[w]}

print('例句文件:', len(files))
print('已收录  :', sum(len(v) for v in sents.values()))
print('应有    :', sum(want.values()))
print('缺例句的词:', len(missing))
if missing:
    print('  示例:', list(missing.items())[:15])
print('多例句的词:', len(over))
if over:
    print('  示例:', list(over.items())[:15])
print('问题行  :', len(problems))
for p in problems[:40]:
    print('  ', p)

if '--write' in sys.argv and not missing and not problems:
    out = {w: sents[w] for w in need}
    os.makedirs(os.path.join(HERE, 'app'), exist_ok=True)
    with open(os.path.join(HERE, 'app', 'sents.js'), 'w', encoding='utf-8') as f:
        f.write('window.CET4_SENTS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')
    with open(os.path.join(D, 'sents.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
    print('已写出 app/sents.js')
elif '--write' in sys.argv:
    print('!! 存在缺漏或问题，未写出')
