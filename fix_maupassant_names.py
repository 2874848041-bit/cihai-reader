#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""给莫泊桑短篇补中文名（数据源 + books.js 同步）。"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, 'data', 'books_en.json')
BOOKS_JS = os.path.join(BASE, 'app', 'books.js')

NAMES = {
    'colonels_ideas': '上校的主意', 'mother_sauvage': '索瓦格妈妈', 'epiphany': '主显节',
    'mustache': '小胡子', 'madame_baptiste': '巴蒂斯特太太', 'question_of_latin': '拉丁文问题',
    'meeting': '相会', 'blind_man': '瞎子', 'indiscretion': '失言', 'family_affair': '家事',
    'beside_schopenhauers_corpse': '在叔本华遗体旁', 'miss_harriet': '哈丽雅特小姐',
    'little_louise_roque': '小路易丝·罗克', 'donkey': '驴子', 'moiron': '穆瓦龙',
    'dispenser_of_holy_water': '圣水分配者', 'parricide': '弑父者', 'bertha': '贝尔塔',
    'patron': '东家', 'door': '门', 'sale': '拍卖', 'impolite_sex': '无礼的性别',
    'wedding_gift': '结婚礼物', 'relic': '圣物', 'monsieur_parent': '帕朗先生',
    'queen_hortense': '奥尔当斯王后', 'timbuctoo': '廷巴克图', 'tombstones': '墓碑',
    'mademoiselle_pearl': '珍珠小姐', 'thief': '小偷', 'clair_de_lune': '月光',
    'waiter_a_bock': '一杯啤酒', 'after': '事后', 'forgiveness': '宽恕',
    'in_the_spring': '春天里', 'queer_night_in_paris': '巴黎的奇异之夜',
    'that_costly_ride': '昂贵的兜风', 'useless_beauty': '无用的美貌', 'father': '父亲',
    'my_uncle_sosthenes': '我的索斯泰纳舅舅', 'baroness': '男爵夫人', 'mother_and_son': '母子',
    'hand': '手', 'tress_of_hair': '一绺头发', 'on_the_river': '河上', 'cripple': '跛子',
    'stroll': '散步', 'alexandre': '亚历山大', 'log': '木头', 'julie_romaine': '朱莉·罗曼',
    'rondoli_sisters': '隆多利姐妹', 'false_gems': '假珠宝', 'fascination': '入迷',
    'yvette_samoris': '伊薇特·萨莫里', 'vendetta': '世仇', 'my_twenty_five_days': '我的二十五天',
    'terror': '恐怖', 'legend_of_mont_st_michel': '圣米歇尔山传说', 'new_years_gift': '新年礼物',
    'friend_patience': '耐心朋友', 'abandoned': '被遗弃的人', 'maison_tellier': '泰勒埃府邸',
    'denis': '德尼', 'my_wife': '我的妻子', 'unknown': '陌生人', 'apparition': '幽灵',
}

books = json.load(open(DATA, encoding='utf-8'))
n = 0
for b in books:
    if b['id'] in NAMES and not b.get('zh'):
        b['zh'] = NAMES[b['id']]
        n += 1
json.dump(books, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False)
print('数据源补名', n, '篇')

# books.js：只替换索引里对应 id 的 zh 字段
s = open(BOOKS_JS, encoding='utf-8').read()
i = 0
for b in books:
    if b['id'] in NAMES:
        # 精确替换 {"id": "xxx", "zh": "", ...}
        old = '"id": "%s", "zh": ""' % b['id']
        new = '"id": "%s", "zh": "%s"' % (b['id'], NAMES[b['id']])
        if old in s:
            s = s.replace(old, new, 1)
            i += 1
open(BOOKS_JS, 'w', encoding='utf-8').write(s)
print('books.js 补名', i, '篇')
