#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从古登堡原文提取短篇与长篇，切段，生成：
  app/books.js            索引 + 短篇全文
  app/chapters/<id>_<n>.js 长篇按章，运行时按需加载
"""
import json
import os
import re

SRC = '/tmp/gut'
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'app')
CHDIR = os.path.join(OUT, 'chapters')
os.makedirs(CHDIR, exist_ok=True)

MAXW = 110
MINW = 12

ROMAN = ('I|II|III|IV|V|VI|VII|VIII|IX|X|XI|XII|XIII|XIV|XV|XVI|XVII|XVIII|XIX|XX|'
         'XXI|XXII|XXIII|XXIV|XXV|XXVI|XXVII|XXVIII|XXIX|XXX|XXXI|XXXII|XXXIII|XXXIV')

# id, 中文名, 英文名, 作者, 来源, 起始标记, 结束标记
SHORTS = [
    ('gift_magi', '麦琪的礼物', 'The Gift of the Magi', 'O. Henry', '2776',
     r'^THE GIFT OF THE MAGI\s*$', r'^A COSMOPOLITE IN A CAF'),
    ('last_leaf', '最后一片叶子', 'The Last Leaf', 'O. Henry', '3707',
     r'^THE LAST LEAF\s*$', r'^THE COUNT AND THE WEDDING GUEST\s*$'),
    ('cop_anthem', '警察与赞美诗', 'The Cop and the Anthem', 'O. Henry', '2776',
     r'^THE COP AND THE ANTHEM\s*$', r'^AN ADJUSTMENT OF NATURE\s*$'),
    ('after_twenty', '二十年以后', 'After Twenty Years', 'O. Henry', '2776',
     r'^AFTER TWENTY YEARS\s*$', r'^LOST ON DRESS PARADE\s*$'),
    ('necklace', '项链', 'The Diamond Necklace', 'Guy de Maupassant', '3080',
     r'^THE DIAMOND NECKLACE\s*$', r'^THE MARQUIS DE FUMEROL\s*$'),
    ('the_bet', '赌', 'The Bet', 'Anton Chekhov', '1732',
     r'^THE BET\s*$', r"^THE HEAD-GARDENER.S STORY\s*$"),
    ('usher', '厄舍府的倒塌', 'The Fall of the House of Usher', 'Edgar Allan Poe', '2148',
     r'^THE FALL OF THE HOUSE OF USHER\s*$', r'^SILENCE.{0,3}A FABLE\s*$'),
    ('happy_prince', '快乐王子', 'The Happy Prince', 'Oscar Wilde', '902',
     r'^The Happy Prince\.\s*$', r'^The Nightingale and the Rose\.?\s*$'),
    ('love_of_life', '热爱生命', 'Love of Life', 'Jack London', '710',
     r'^LOVE OF LIFE\s*$', r"^A DAY.S LODGING\s*$"),
    ('owl_creek', '鹰溪桥上', 'An Occurrence at Owl Creek Bridge', 'Ambrose Bierce', '375',
     r'^I\s*$', r'^\*\*\*\s*END OF'),
    ('garden_party', '花园茶会', 'The Garden Party', 'Katherine Mansfield', '1429',
     r'^The Garden-Party\s*$', r'^The Daughters of the Late Colonel\s*$'),
    ('running_governor', '竞选州长', 'Running for Governor', 'Mark Twain', '3189',
     r'^RUNNING FOR GOVERNOR', r'^HANDY ANDY\.?\s*$'),
    # ---- v3.1 新增短篇 ----
    ('mammon_archer', '财神与爱神', 'Mammon and the Archer', 'O. Henry', '2776',
     r'^MAMMON AND THE ARCHER\s*$', r'^SPRINGTIME . LA CARTE\s*$'),
    ('green_door', '绿门', 'The Green Door', 'O. Henry', '2776',
     r'^THE GREEN DOOR\s*$', r"^FROM THE CABBY.S SEAT\s*$"),
    ('service_of_love', '爱的牺牲', 'A Service of Love', 'O. Henry', '2776',
     r'^A SERVICE OF LOVE\s*$', r'^THE COMING-OUT OF MAGGIE\s*$'),
    ('furnished_room', '带家具出租的房间', 'The Furnished Room', 'O. Henry', '2776',
     r'^THE FURNISHED ROOM\s*$', r'^THE BRIEF D.BUT OF TILDY\s*$'),
    ('nightingale', '夜莺与玫瑰', 'The Nightingale and the Rose', 'Oscar Wilde', '902',
     r'^The Nightingale and the Rose\.\s*$', r'^The Selfish Giant\.\s*$'),
    ('selfish_giant', '自私的巨人', 'The Selfish Giant', 'Oscar Wilde', '902',
     r'^The Selfish Giant\.\s*$', r'^The Devoted Friend\.\s*$'),
    ('devoted_friend', '忠实的朋友', 'The Devoted Friend', 'Oscar Wilde', '902',
     r'^The Devoted Friend\.\s*$', r'^The Remarkable Rocket\.\s*$'),
    ('black_cat', '黑猫', 'The Black Cat', 'Edgar Allan Poe', '2148',
     r'^THE BLACK CAT\.\s*$', r'^THE FALL OF THE HOUSE OF USHER\s*$'),
    ('cask', '一桶白葡萄酒', 'The Cask of Amontillado', 'Edgar Allan Poe', '2148',
     r'^THE CASK OF AMONTILLADO\.\s*$', r'^THE IMP OF THE PERVERSE\s*$'),
    ('tell_tale', '泄密的心', 'The Tell-Tale Heart', 'Edgar Allan Poe', '2148',
     r'^THE TELL-TALE HEART\.\s*$', r'^BERENICE\s*$'),
    ('boule_suif', '羊脂球', 'Boule de Suif', 'Guy de Maupassant', '3077',
     r'^BOULE DE SUIF\s*$', r'^TWO FRIENDS\s*$'),
    ('two_friends', '两个朋友', 'Two Friends', 'Guy de Maupassant', '3077',
     r'^TWO FRIENDS\s*$', r"^THE LANCER.S WIFE\s*$"),
    ('scandal', '波希米亚丑闻', 'A Scandal in Bohemia', 'Arthur Conan Doyle', '1661',
     r'^I\. A SCANDAL IN BOHEMIA\s*$', r'^II\. THE RED-HEADED LEAGUE\s*$'),
    ('misery', '苦恼', 'Misery', 'Anton Chekhov', '1732',
     r'^MISERY\s*$', r'^CHAMPAGNE\s*$'),
    ('jumping_frog', '卡拉韦拉斯县驰名的跳蛙',
     'The Celebrated Jumping Frog of Calaveras County', 'Mark Twain', '3189',
     r'^THE FROG JUMPING OF THE COUNTY OF CALAVERAS\s*$',
     r'^SPIRIT OF THE TENNESSEE PRESS\s*$'),
]

# id, 中文名, 英文名, 作者, 来源, 章标题正则, 从第几行之后开始找章（跳过目录）
NOVELS = [
    ('gatsby', '了不起的盖茨比', 'The Great Gatsby', 'F. Scott Fitzgerald', '64317',
     r'^\s*(%s)\s*$' % ROMAN, 55),
    ('pride', '傲慢与偏见', 'Pride and Prejudice', 'Jane Austen', '1342',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('jane_eyre', '简·爱', 'Jane Eyre', 'Charlotte Brontë', '1260',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('study_scarlet', '血字的研究', 'A Study in Scarlet', 'Arthur Conan Doyle', '244',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('treasure', '金银岛', 'Treasure Island', 'Robert Louis Stevenson', '120',
     r'^\s*(%s)\s*$' % ROMAN, 140),
    ('tom_sawyer', '汤姆·索亚历险记', 'The Adventures of Tom Sawyer', 'Mark Twain', '74',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('two_cities', '双城记', 'A Tale of Two Cities', 'Charles Dickens', '98',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('wuthering', '呼啸山庄', 'Wuthering Heights', 'Emily Brontë', '768',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('dorian', '道林·格雷的画像', 'The Picture of Dorian Gray', 'Oscar Wilde', '174',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('alice', '爱丽丝梦游仙境', "Alice's Adventures in Wonderland", 'Lewis Carroll', '11',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('call_wild', '野性的呼唤', 'The Call of the Wild', 'Jack London', '215',
     r'^\s*CHAPTER\s+[IVXLCDM\d]+', 0),
    ('jekyll', '化身博士', 'Strange Case of Dr Jekyll and Mr Hyde', 'Robert Louis Stevenson', '43',
     r'^\s*(STORY OF THE DOOR|SEARCH FOR MR\. HYDE|DR\. JEKYLL WAS QUITE AT EASE|'
     r'THE CAREW MURDER CASE|INCIDENT OF THE LETTER|INCIDENT OF DR\. LANYON|'
     r'INCIDENT AT THE WINDOW|THE LAST NIGHT|DR\. LANYON.S NARRATIVE|'
     r'HENRY JEKYLL.S FULL STATEMENT OF THE CASE)\s*$', 70),
    # ---- v3.1 新增长篇 ----
    ('midsummer', '仲夏夜之梦', "A Midsummer Night's Dream", 'William Shakespeare', '1514',
     r'^\s*ACT [IVX]+\s*$', 100, {'drama': True}),
    ('romeo', '罗密欧与朱丽叶', 'Romeo and Juliet', 'William Shakespeare', '1513',
     r'^\s*ACT [IVX]+\s*$', 140, {'drama': True}),
    ('hamlet', '哈姆雷特', 'Hamlet', 'William Shakespeare', '1524',
     r'^\s*ACT [IVX]+\s*$', 100, {'drama': True}),
    ('macbeth', '麦克白', 'Macbeth', 'William Shakespeare', '1533',
     r'^\s*ACT [IVX]+\s*$', 120, {'drama': True}),
    ('merchant', '威尼斯商人', 'The Merchant of Venice', 'William Shakespeare', '2243',
     r'^\s*Actus [a-z]+\.?\s*$', 118, {'drama': True}),
    ('crusoe', '鲁滨逊漂流记', 'Robinson Crusoe', 'Daniel Defoe', '521',
     r'^\s*CHAPTER [IVXLCDM\d]+', 74, {'lead_title': 'START IN LIFE'}),
    ('leagues', '海底两万里', 'Twenty Thousand Leagues under the Sea', 'Jules Verne', '164',
     r'^\s*(CHAPTER [IVXLCDM]+|A SHIFTING REEF)\s*$', 115),
    ('baskerville', '巴斯克维尔的猎犬', 'The Hound of the Baskervilles',
     'Arthur Conan Doyle', '2852',
     r'^\s*(Chapter \d+\.?|Mr\. Sherlock Holmes)\s*$', 80),
    ('oz', '绿野仙踪', 'The Wonderful Wizard of Oz', 'L. Frank Baum', '55',
     r'^\s*(Chapter [IVXLCDM]+|The Cyclone)\s*$', 100),
    ('oliver', '雾都孤儿', 'Oliver Twist', 'Charles Dickens', '730',
     r'^\s*CHAPTER [IVXLCDM]+\.?\s*$', 141),
    ('little_women', '小妇人', 'Little Women', 'Louisa May Alcott', '514',
     r'^\s*CHAPTER (?:[IVXLCDM]+|[A-Z]+|\d+)', 91),
]


def read_src(fid, keep_offset=False):
    raw = open(os.path.join(SRC, fid + '.txt'), encoding='utf-8', errors='ignore').read()
    raw = raw.replace('\r\n', '\n').replace('\r', '\n')
    off = 0
    m = re.search(r'\*\*\*\s*START OF (?:THE|THIS) PROJECT GUTENBERG EBOOK[^\n]*\n', raw)
    if m:
        off = raw[:m.end()].count('\n')
        raw = raw[m.end():]
    m = re.search(r'\*\*\*\s*END OF (?:THE|THIS) PROJECT GUTENBERG EBOOK', raw)
    if m:
        raw = raw[:m.start()]
    return (raw, off) if keep_offset else raw


def clean_para(t):
    t = re.sub(r'\[Illustration[^\]]*\]', ' ', t)
    t = re.sub(r'\[Pg \d+\]', ' ', t)
    t = re.sub(r'\{[^}]{0,40}\}', ' ', t)      # 图片占位
    t = t.replace('_', '')
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([,.;:!?])', r'\1', t)
    return t.strip()


def split_paras(text, drama=False):
    blocks = re.split(r'\n\s*\n', text)
    paras = [clean_para(b) for b in blocks]
    paras = [p for p in paras if p]
    out = []
    for p in paras:
        if len(p.split()) <= MAXW:
            out.append(p)
            continue
        sents = re.split(r'(?<=[.!?])\s+', p)
        cur = []
        for s in sents:
            cur.append(s)
            if len(' '.join(cur).split()) >= MAXW * 0.6:
                out.append(' '.join(cur))
                cur = []
        if cur:
            out.append(' '.join(cur))
    if drama:
        # 戏剧：保留说话人短行，不做合并
        return [p for p in out if len(p.split()) >= 1]
    merged = []
    for p in out:
        if merged and len(p.split()) < MINW:
            merged[-1] = merged[-1] + ' ' + p
        else:
            merged.append(p)
    return [p for p in merged if len(p.split()) >= 3]


def extract_short(cfg):
    sid, zh, en, author, fid, start_re, end_re = cfg
    lines = read_src(fid).split('\n')
    si = None
    for i, ln in enumerate(lines):
        if re.match(start_re, ln.strip()):
            si = i                      # 取最后一次出现（跳过目录）
    if si is None:
        return None, '找不到起始标记'
    ei = len(lines)
    for i in range(si + 1, len(lines)):
        if re.match(end_re, lines[i].strip()):
            ei = i
            break
    paras = split_paras('\n'.join(lines[si + 1:ei]))
    if len(paras) < 5:
        return None, '段落太少(%d)' % len(paras)
    return {'id': sid, 'zh': zh, 'en': en, 'author': author, 'kind': 'short',
            'paras': paras}, None


def extract_novel(cfg):
    nid, zh, en, author, fid, chap_re, minline = cfg[:7]
    opts = cfg[7] if len(cfg) > 7 else {}
    drama = bool(opts.get('drama'))
    lead_title = opts.get('lead_title')
    text, off = read_src(fid, keep_offset=True)
    lines = text.split('\n')
    start = max(0, minline - off)          # minline 按原始文件行号给，扣掉被剥掉的头部
    marks = [(i, lines[i].strip()) for i in range(start, len(lines))
             if re.match(chap_re, lines[i].strip(), re.I)]
    chapters = []
    if len(marks) < 2:
        paras = split_paras('\n'.join(lines[start:]), drama)
        chapters.append({'t': en, 'paras': paras})
    else:
        # 首章无标题行时，把 start 到第一个章标记之间的内容作为第一章
        if lead_title and marks[0][0] - start > 5:
            paras = split_paras('\n'.join(lines[start:marks[0][0]]), drama)
            if len(paras) >= 2:
                chapters.append({'t': lead_title, 'paras': paras})
        for k, (idx, head) in enumerate(marks):
            end = marks[k + 1][0] if k + 1 < len(marks) else len(lines)
            body_lines = lines[idx + 1:end]
            # 罗马数字单独成行时，下一行常是章节名
            title = head
            if re.match(r'^(%s)$' % ROMAN, head):
                for j in range(1, 4):
                    nxt = body_lines[j - 1].strip() if j - 1 < len(body_lines) else ''
                    if nxt and len(nxt.split()) <= 10 and not nxt.endswith('.'):
                        title = 'Chapter %s · %s' % (head, nxt)
                        body_lines = body_lines[j:]
                        break
                else:
                    title = 'Chapter %s' % head
            elif re.match(r'^CHAPTER', head, re.I):
                title = head
            elif re.match(r'^Actus', head, re.I):
                latin = {'primus': 'I', 'secundus': 'II', 'tertius': 'III',
                         'quartus': 'IV', 'quintus': 'V'}
                w = re.sub(r'[^a-z]', '', head.lower().replace('actus', ''))
                title = 'ACT %s' % latin.get(w, head)
            paras = split_paras('\n'.join(body_lines), drama)
            if len(paras) < 2:
                continue
            chapters.append({'t': clean_para(title), 'paras': paras})
    if not chapters:
        return None, '没有解析出章节'
    return {'id': nid, 'zh': zh, 'en': en, 'author': author, 'kind': 'novel',
            'chapters': chapters}, None


def main():
    books, problems = [], []
    for cfg in SHORTS:
        b, err = extract_short(cfg)
        if err:
            problems.append((cfg[0], err)); continue
        books.append(b)
        print('短篇 %-16s %-30s %4d 段 %6d 词' % (
            b['id'], b['en'][:28], len(b['paras']),
            sum(len(p.split()) for p in b['paras'])))
    for cfg in NOVELS:
        b, err = extract_novel(cfg)
        if err:
            problems.append((cfg[0], err)); continue
        books.append(b)
        print('长篇 %-14s %-30s %3d 章 %6d 段 %7d 词' % (
            b['id'], b['en'][:28], len(b['chapters']),
            sum(len(c['paras']) for c in b['chapters']),
            sum(len(p.split()) for c in b['chapters'] for p in c['paras'])))
    if problems:
        print('\n有问题：')
        for p in problems:
            print('  ', p)

    index, short_data = [], {}
    for b in books:
        if b['kind'] == 'short':
            nw = sum(len(p.split()) for p in b['paras'])
            index.append({'id': b['id'], 'zh': b['zh'], 'en': b['en'], 'author': b['author'],
                          'kind': 'short', 'ch': 1, 'paras': len(b['paras']), 'words': nw})
            short_data[b['id']] = {'paras': b['paras'], 'zh': []}
        else:
            nw = sum(len(p.split()) for c in b['chapters'] for p in c['paras'])
            index.append({'id': b['id'], 'zh': b['zh'], 'en': b['en'], 'author': b['author'],
                          'kind': 'novel', 'ch': len(b['chapters']),
                          'paras': sum(len(c['paras']) for c in b['chapters']), 'words': nw,
                          'titles': [c['t'] for c in b['chapters']]})
            for n, c in enumerate(b['chapters'], 1):
                with open(os.path.join(CHDIR, '%s_%d.js' % (b['id'], n)), 'w',
                          encoding='utf-8') as f:
                    f.write('window.__CH&&window.__CH(%s,%d,%s);\n' % (
                        json.dumps(b['id'], ensure_ascii=False), n,
                        json.dumps({'t': c['t'], 'paras': c['paras'], 'zh': []},
                                   ensure_ascii=False)))
    with open(os.path.join(OUT, 'books.js'), 'w', encoding='utf-8') as f:
        f.write('window.CET4_BOOKS=' + json.dumps(index, ensure_ascii=False) + ';\n')
        f.write('window.CET4_SHORT=' + json.dumps(short_data, ensure_ascii=False) + ';\n')
    # 英文原文单独存一份，供翻译脚本读取
    with open(os.path.join(BASE, 'data', 'books_en.json'), 'w', encoding='utf-8') as f:
        json.dump(books, f, ensure_ascii=False)
    print('\n已写出 books.js（%d 本）与 chapters/（%d 个文件）' % (
        len(index), len([x for x in os.listdir(CHDIR) if x.endswith('.js')])))


if __name__ == '__main__':
    main()
