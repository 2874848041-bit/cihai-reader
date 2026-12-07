#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建四级词库 words.json

数据源（全部公开可获取）：
  cet4.json   KyleBing/english-vocabulary  四级大纲词表（4544 词，含词性与释义）
  junior.json KyleBing/english-vocabulary  初中课标词表（用于标记「已学会」）
  q_cet4.json RealKai42/qwerty-learner     四级音标
  coca.json   RealKai42/qwerty-learner     COCA 20000 词频表（用于按词频排序）

输出：
  ../data/words.js   window.CET4_WORDS = [...]
  words.json         同内容，便于脚本处理
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, 'data')

def load(name):
    with open(os.path.join(D, name), encoding='utf-8') as f:
        return json.load(f)

cet_raw = load('cet4.json')
jr_raw = load('junior.json')
q_raw = load('q_cet4.json')
coca_raw = load('coca.json')

# ---------- 词表 ----------
words = {}
for x in cet_raw:
    w = x['word'].strip().lower()
    if not re.fullmatch(r'[a-z][a-z\-]*', w):
        continue
    if w in words:
        continue
    words[w] = x

junior = {x['word'].strip().lower() for x in jr_raw}
# 人教版小学 + 初中课标词表（qwerty-learner），与上面合并后作为「已学会」判定集
pep_path = os.path.join(D, 'pep_basic.txt')
if os.path.exists(pep_path):
    with open(pep_path, encoding='utf-8') as f:
        junior |= {ln.strip().lower() for ln in f if ln.strip()}

# ---------- 音标 + 词频 ----------
phonetic = {}
for x in q_raw:
    p = (x.get('usphone') or x.get('ukphone') or '').strip()
    if p:
        phonetic[x['name'].strip().lower()] = p
rank = {}
for i, x in enumerate(coca_raw):
    n = x['name'].strip().lower()
    rank[n] = i + 1
    p = (x.get('usphone') or x.get('ukphone') or '').strip()
    if p and n not in phonetic:
        phonetic[n] = p

# 英式拼写 -> 美式拼写（用于查音标和词频）
BR2US = {
    'defence': 'defense', 'flavour': 'flavor', 'honour': 'honor',
    'neighbour': 'neighbor', 'metre': 'meter', 'kilometre': 'kilometer',
    'grey': 'gray', 'cheque': 'check', 'practise': 'practice',
    'sulphur': 'sulfur', 'waggon': 'wagon', 'plough': 'plow',
    'odour': 'odor', 'storey': 'story', 'marvellous': 'marvelous',
    'dishonour': 'dishonor', 'farther': 'further', 'reflexion': 'reflection',
    'reservior': 'reservoir', 'cigaret': 'cigarette', 'kilogram': 'kilogram',
    'outwards': 'outward', 'ampere': 'ampere', 'centre': 'center',
    'favourable': 'favorable', 'harbour': 'harbor', 'aluminium': 'aluminum',
    'civilize': 'civilize', 'industrialize': 'industrialize',
    'draught': 'draft', 'gramme': 'gram', 'accessary': 'accessory',
    'mechanics': 'mechanics', 'goods': 'goods', 'ox': 'ox',
}

# 少数词在公开词频/音标表里查不到，手工补音标（IPA，美式）
MANUAL_PH = {
    'advocator': 'ˈædvəkeɪtər', 'aviate': 'ˈeɪvieɪt', 'dissatisfy': 'dɪsˈsætɪsfaɪ',
    'distracted': 'dɪˈstræktɪd', 'easygoing': 'ˈiːziˌɡoʊɪŋ',
    'expressiveness': 'ɪkˈspresɪvnəs', 'groundlessly': 'ˈɡraʊndləsli',
    'hardworking': 'ˈhɑːrdˌwɜːrkɪŋ', 'impermanent': 'ɪmˈpɜːrmənənt',
    'impermanency': 'ɪmˈpɜːrmənənsi', 'interconnect': 'ˌɪntərkəˈnekt',
    'irrationally': 'ɪˈræʃənəli', 'postgraduate': 'ˌpoʊstˈɡrædʒuət',
    'repave': 'ˌriːˈpeɪv', 'restock': 'ˌriːˈstɑːk', 'riotous': 'ˈraɪətəs',
    'showmanship': 'ˈʃoʊmənʃɪp', 'takeoff': 'ˈteɪkɔːf', 'toothache': 'ˈtuːθeɪk',
    'unaffordable': 'ˌʌnəˈfɔːrdəbl', 'overcharge': 'ˌoʊvərˈtʃɑːrdʒ',
    'prohibitively': 'prəˈhɪbətɪvli', 'reframe': 'ˌriːˈfreɪm',
    'misguide': 'ˌmɪsˈɡaɪd', 'groundsheet': 'ˈɡraʊndʃiːt',
    'immeasurable': 'ɪˈmeʒərəbl', 'headquarter': 'ˈhedkwɔːrtər',
    'preferentially': 'ˌprefəˈrenʃəli', 'backslide': 'ˈbækslaɪd',
    'startup': 'ˈstɑːrtʌp', 'badminton': 'ˈbædmɪntən', 'britain': 'ˈbrɪtn',
    'displease': 'dɪsˈpliːz', 'fahrenheit': 'ˈfærənhaɪt',
    'microcomputer': 'ˈmaɪkroʊkəmˌpjuːtər', 'mutton': 'ˈmʌtn',
    'oceania': 'ˌoʊʃiˈæniə', 'outskirt': 'ˈaʊtskɜːrt',
}

# 明显是专有名词/月份/国家名，不作为记忆词，标记为已学会
PROPER = {
    'africa', 'america', 'asia', 'atlantic', 'australia', 'austria', 'april',
    'august', 'britain', 'canada', 'china', 'chinese', 'christmas', 'december',
    'england', 'english', 'europe', 'european', 'february', 'france', 'french',
    'germany', 'german', 'greece', 'greek', 'india', 'indian', 'italy',
    'italian', 'japan', 'japanese', 'january', 'july', 'june', 'march', 'may',
    'november', 'october', 'oceania', 'pacific', 'russia', 'russian',
    'scotland', 'september', 'spain', 'sweden', 'switzerland', 'britain',
}

def look(w, table):
    if w in table:
        return table[w]
    alt = BR2US.get(w)
    if alt and alt in table:
        return table[alt]
    return None

entries = []
DROP = {'negro'}  # 过时且带歧视色彩的词，不收入词库
for w, raw in words.items():
    if w in DROP:
        continue
    ph = look(w, phonetic) or MANUAL_PH.get(w)
    rk = look(w, rank)
    if ph is None and rk is None:
        continue  # 既无音标又无词频，放弃
    trs = raw.get('translations') or []
    if not trs:
        continue
    # 释义：带词性，最多取前 3 个义项；丢掉没有汉字的脏数据（如 "a." "n."）
    parts = []
    for t in trs:
        ty = (t.get('type') or '').strip()
        tx = (t.get('translation') or '').strip()
        if not tx or not re.search(r'[\u4e00-\u9fff]', tx):
            continue
        parts.append((ty + ' ' + tx) if ty else tx)
        if len(parts) >= 3:
            break
    if not parts:
        continue
    pos = (trs[0].get('type') or '').strip()
    entries.append({
        'w': w,
        'p': ph or '',
        't': '；'.join(parts),
        'pos': pos,
        'f': rk if rk else 99999,
        's': 1 if (w in junior or w in PROPER) else 0,
    })

# ---------- 排序：需背词按词频升序在前，已学会词在后 ----------
need = sorted([e for e in entries if not e['s']], key=lambda e: (e['f'], e['w']))
done = sorted([e for e in entries if e['s']], key=lambda e: (e['f'], e['w']))

CORE_N = 1500
for i, e in enumerate(need):
    e['c'] = 1 if i < CORE_N else 0
for e in done:
    e['c'] = 0

out = []
for i, e in enumerate(need + done):
    out.append({'i': i, 'w': e['w'], 'p': e['p'], 't': e['t'], 'pos': e['pos'],
                'f': e['f'], 'c': e['c'], 's': e['s']})

with open(os.path.join(D, 'words.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))
with open(os.path.join(os.path.dirname(D), 'app', 'words.js'), 'w', encoding='utf-8') as f:
    f.write('window.CET4_WORDS=' + json.dumps(out, ensure_ascii=False, separators=(',', ':')) + ';\n')

ncore = sum(1 for e in out if e['c'])
nneed = sum(1 for e in out if not e['s'])
nskip = sum(1 for e in out if e['s'])
noph = sum(1 for e in out if not e['p'])
print('总词数      :', len(out))
print('需背词      :', nneed)
print('  核心词    :', ncore)
print('  非核心词  :', nneed - ncore)
print('已学会(跳过):', nskip)
print('缺音标      :', noph, [e['w'] for e in out if not e['p']][:20])
print('例句待生成  :', ncore * 2 + (nneed - ncore) * 1)
print('前 10 需背词:', [e['w'] for e in out[:10]])
print('核心末尾    :', [e['w'] for e in out[CORE_N - 3:CORE_N]])
