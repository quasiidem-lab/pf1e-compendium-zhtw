# -*- coding: utf-8 -*-
r"""從果園 CHM 產「變體、變體能力、種族特性、背景特性」四包的對照檔（繁中＋簡體）。

    python _build/chm_packs.py          # 寫 translations/ 四個檔＋簡體模組同名四個檔＋_build/審核/ 的收錄表、待核表
    python _build/chm_packs.py --dry    # 只印統計，不寫
    跑完照例接 python _build/apply_terms.py

這四類 CHM 沒有條目錨點，所以不走 build_chm.py，靠版面認標題（「中文名（English）」）。
條目清單與英文原文直接讀 Foundry 裝好的合集包，**每條都拿英文原文核對才收**：

  1. 歸屬：變體能力只在「該變體那一節」裡找；種族特性要看得出是那個種族；背景特性要在背景頁
  2. 數字：英文原文裡的數字（等級、加值、骰數、距離）要大半出現在中文內文
  3. 長度：中文字數跟英文字元數的比例要合理（太短＝只有摘要或切斷，太長＝吃進下一條）
  沒過的不寫進對照檔，列在 審核/四包-待核.tsv 並寫明原因。

挑條目與核對只在繁體頁做一次；簡體版的內文取 CHM 簡體版同一頁的同一行（繁體頁是從簡體頁轉的，行數一樣），
行對不上的才從繁體轉字形，跑完會印有幾條。

同名條目用文件 ID 當鍵（Babele 先比對 ID 再比對名稱）。
壞掉時的症狀：某包收錄數掉到 0 → 合集包路徑變了，或 CHM 換了標題寫法（看 HEAD）。
"""
import argparse, bisect, csv, html, re, sys, time
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, r'D:\TRPG\4_工具與筆記\戰役儀表板')
import build_chm as B  # noqa: E402
from fvtt_ldb import read_collection  # noqa: E402

DATA = HERE.parents[2]
TREE = 'zh-tw'
C = '\u4e00-\u9fff'

CLASS_ZH = {
    'Alchemist': '鍊金術師', 'Antipaladin': '反聖武士', 'Arcanist': '奧能師', 'Barbarian': '野蠻人',
    'Bard': '吟遊詩人', 'Bloodrager': '血脈狂怒者', 'Brawler': '拳師', 'Cavalier': '騎士', 'Cleric': '牧師',
    'Druid': '德魯伊', 'Fighter': '戰士', 'Gunslinger': '槍手', 'Hunter': '獵人', 'Inquisitor': '審判者',
    'Investigator': '調查員', 'Kineticist': '操念使', 'Magus': '魔戰士', 'Medium': '通靈者',
    'Mesmerist': '催眠師', 'Monk': '武僧', 'Ninja': '忍者', 'Occultist': '秘學士', 'Oracle': '先知',
    'Paladin': '聖武士', 'Psychic': '異能者', 'Ranger': '遊俠', 'Rogue': '遊蕩者', 'Samurai': '武士',
    'Shaman': '薩滿', 'Shifter': '變形者', 'Skald': '歌者', 'Slayer': '殺手', 'Sorcerer': '術士',
    'Spiritualist': '喚魂師', 'Summoner': '召喚師', 'Swashbuckler': '遊蕩劍客', 'Vigilante': '俠客',
    'Warpriest': '戰鬥祭司', 'Witch': '女巫', 'Wizard': '法師',
}

BREAK = re.compile(r'<BR\b[^>]*>|</?(?:TABLE|TBODY|TR|TD|P|DIV|HR|H\d|LI|UL|OL|BLOCKQUOTE|CENTER)\b[^>]*>', re.I)
EN = r"[A-Za-z][A-Za-z0-9'\-/&+,:! ]{1,70}"
LEAD = r'^[\s●•◆★*·■◎]*(?:【[^】]{1,8}】\s*)?\d?\s*'
ABIL = r'(?:Ex|Su|Sp|EX|SU|SP|ex|su|sp)'
# 中文名（標籤）（English）；標籤可能是【女巫變體】（戰鬥）（Su），英文前也可能先寫 Ex
HEAD = re.compile(rf'{LEAD}(?:[{C}]{{2,8}}(?:：| - ))?([{C}][{C}·‧・\-—－、！／/]{{0,20}}|[{C}][{C}，、！]{{2,20}}(?=\s*[（(]))'
                  rf'(?:\s*(?:[（(【\[][{C}、，,]{{1,10}}[）)】\]]|[（(]\s*{ABIL}\s*[）)]))*\s*[：:]?\s*[（(\[【]*\s*(?:{ABIL}\s*[，,]\s*)?({EN})')
# English中文名（標籤）
HEAD_EN = re.compile(rf'^[\s●•◆★*·■◎]*([A-Z][A-Za-z\'\- ]{{3,50}}?)\s*([{C}][{C}·‧]{{1,12}})\s*(?:[（(【][^）)】]{{1,12}}[）)】])?\s*(?:[：:]|$)')
# 中英分兩行：上一行只有中文名，這一行只有英文
ONLY_ZH = re.compile(rf'{LEAD}([{C}][{C}·‧－\-]{{1,14}})\s*(?:[（(【][{C}]{{1,10}}[）)】])?$')
ONLY_EN = re.compile(rf'^[（(]?\s*([A-Z][A-Za-z\'\- ]{{2,50}}?)\s*(?:[（(][^）)]{{0,40}}[）)])?\s*[）)]?$')
# 條目裡的欄位小標，不是下一條的標題
FIELD = re.compile(r'^(?:出自|出處|來源|類型|類別|需求|要求|先決條件|前置條件|效果|好處|利益|益處|收益|先祖|典型陣營|獸性特徵|替換|屬性調整|背景效果|特殊|專長效果|說明|備註|影響|風味|特性效果|特徵效果)')
FIELD_HEAD = re.compile(r'^(?:替換.+|(?:特性|特徵|專長|背景)?效果|先決條件|前置條件|出自|來源|類型|需求|特殊|好處)$')
BB = re.compile(r'\[/?(?:b|i|u|s|color|size|url|font|hr|td|tr|table|quote|center|list|li|img)(?:=[^\]]*)?\]', re.I)
ZH_ONLY = re.compile(rf'^[\s●•◆★*·■◎]*([{C}][{C}·‧、和與及]{{1,14}})\s*(?:[（(](?:Ex|Su|Sp|特異能力|超自然能力|類法術能力)[）)])?\s*[：:]', re.I)
FIXED_ZH = {   # 頁面常只寫中文、不附英文的固定小標
    'weaponandarmorproficiency': re.compile(r'武器[和與及]?(?:護甲|防具|盔甲)(?:擅長|熟練)|(?:護甲|盔甲)[和與及]?武器擅長'),
    'classskills': re.compile(r'(?:本職|職業)技能'),
    'alignment': re.compile(r'陣營'),
    'bonusfeats': re.compile(r'獎勵專長'), 'bonusfeat': re.compile(r'獎勵專長'),
    'spellcasting': re.compile(r'施法'), 'spells': re.compile(r'法術'),
}


def key(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def norm(s):
    return re.sub(r'\s+', ' ', re.sub(r'\s*[—–]+\s*', ' - ', re.sub(r'[’‘`´]', "'", s))).strip()


class Line:
    __slots__ = ('raw', 't', 'pos', 'end', 'zh', 'en', 'k', 'solo', 'sig', 'bold', 'zhonly', 'table', 'pg', 'ix')


def page_lines(name, tree=TREE):
    s = B.page(tree, name)
    b = re.search(r'<BODY\b[^>]*>', s, re.I)
    start = b.end() if b else 0
    e = s.upper().rfind('</BODY>')
    end = e if e > start else len(s)
    # 表格整塊算一行，不在裡面找標題
    def layout(t):
        cells = len(re.findall(r'<TD\b', t, re.I)) or 1
        return len(B.text(t)) / cells > 150
    marks = [(m.start(), m.end(), True) for m in re.finditer(r'<TABLE\b.*?</TABLE>', s[:end], re.S | re.I)
             if m.start() >= start and not layout(m[0])]
    st, en = [a for a, _, _ in marks], [z for _, z, _ in marks]

    def in_table(x):
        q = bisect.bisect_right(st, x) - 1
        return q >= 0 and x < en[q]
    marks += [(m.start(), m.end(), False) for m in BREAK.finditer(s, start, end) if not in_table(m.start())]
    marks.sort()
    out, last = [], start

    def add(a, z, table=False):
        raw = s[a:z]
        t = norm(B.text(raw).replace('\u3000', ' '))
        if not t:
            return
        L = Line()
        L.raw, L.t, L.pos, L.end, L.table = raw, t, a, z, table
        L.pg, L.ix = name, len(out)
        L.zh = L.en = L.k = ''
        L.solo = False
        L.zhonly = ''
        L.bold = bool(re.match(r'(?:\s|&nbsp;|<(?!/?(?:B|STRONG)\b)[^>]*>|　)*<(?:B|STRONG)\b', raw, re.I))
        L.sig = (tuple(sorted(set(re.findall(r'\bc-[0-9a-f]{6}\b', raw))))[:1], 'bbc_size' in raw or 'bbcsize' in raw)
        if not table:
            m = HEAD.match(t)
            if m and re.search(rf'[{C}]', m[1]) and not FIELD_HEAD.match(m[1]):
                rest = re.sub(r'^\s*[，,][^）)。；]{1,40}(?=[）)])', '', t[m.end():])
                inline = re.match(r'[^。；]{0,24}?[：:]', rest) or re.search(r'[：:]\s*$', m[2])
                solo = len(rest) < 45 and not re.search(r'[。；，]', re.sub(r'[（(【\[].*?[）)】\]]', '', rest))
                if inline or solo or re.match(r'\s*[）)]', rest):
                    en = re.split(r',\s*(?:Ex|Su|Sp)\b|\s+(?:Ex|Su|Sp)\b', re.sub(r',\s*\d+\s*RP.*$', '', m[2].rstrip(' :,')))[0].strip(' ,:')
                    zh = re.sub(rf'\s*[-－—][{C}]{{2,6}}變體$', '', m[1].strip(' -—－、／/'))
                    zh = re.sub('(?<=..)(?:%s)變體$' % '|'.join(CLASS_ZH.values()), '', zh)
                    L.zh, L.en, L.k, L.solo = zh, en, key(en), bool(solo)
            if not L.k:
                e = HEAD_EN.match(t)
                if e:
                    L.zh, L.en, L.k, L.solo = e[2], e[1].strip(), key(e[1]), len(t) < 70
            if not L.k and out and len(out[-1].t) < 26 and not out[-1].k and not out[-1].table:
                z, e = ONLY_ZH.match(out[-1].t), ONLY_EN.match(t)
                if z and e:
                    L.zh, L.en, L.k, L.solo, L.sig = z[1], e[1].strip(), key(e[1]), True, out[-1].sig
            if not L.k:
                z = ZH_ONLY.match(t)
                if z and L.bold and not FIELD.match(z[1]):
                    L.zhonly = z[1]
        out.append(L)
    for a, z, tb in marks:
        if a > last:
            add(last, a)
        if tb:
            add(a, z, True)
        last = max(last, z)
    if end > last:
        add(last, end)
    return out


def en_plain(d):
    d = re.sub(r'@\w+\[[^\]]*\]\{([^}]*)\}', r'\1', d or '')
    d = re.sub(r'<p>\s*<strong>(?:Level|Race|Replaced Trait\(s\)|Requirements?)</strong>.*?(?:</p>|<hr\s*/?>)', ' ', d, flags=re.S)
    return norm(html.unescape(re.sub(r'<[^>]+>', ' ', d)))


def nums(s):
    return set(re.findall(r'\d+', re.sub(r'(?<=\d),(?=\d{3})', '', s)))


ZH_NUM = {'一': '1', '二': '2', '兩': '2', '三': '3', '四': '4', '五': '5', '六': '6', '七': '7', '八': '8', '九': '9', '十': '10', '半': '2'}


def verify(en, zh, whole=False):
    """英文原文與中文內文對不對得起來。回傳 '' ＝通過，否則是原因。"""
    a, b = nums(en), nums(zh) | {ZH_NUM[c] for c in zh if c in ZH_NUM}
    if a:
        hit = len(a & b) / len(a)
        if hit < (0.6 if len(a) > 2 else 0.5):
            return f'數字對不上（英文 {",".join(sorted(a, key=int)[:10])}）'
        extra = nums(zh) - a
        if not whole and len(extra) > max(3, len(a)):
            return f'中文多出數字（{",".join(sorted(extra, key=int)[:8])}）'
    n = len(re.findall(f'[{C}]', zh))
    if len(en) >= 60:
        r = n / len(en)
        if r < 0.17:
            return f'中文太短（{n} 字對英文 {len(en)} 字元）'
        if r > (1.3 if whole else 0.95):
            return f'中文太長（{n} 字對英文 {len(en)} 字元）'
    elif n > 150:
        return f'中文太長（{n} 字對英文 {len(en)} 字元）'
    return '' if n >= 4 else '中文內文空白'


def split_head(L):
    """標題行裡冒號後面的內文（保留粗斜體）。沒有內文回 ''。"""
    if L.solo and not re.search(r'[：:]\s*\S{6,}', L.t):
        return ''
    # 在 raw 裡找到標題結束後的第一個冒號
    plain, i, raw = '', 0, L.raw
    m0 = HEAD.match(L.t) or HEAD_EN.match(L.t) or ZH_ONLY.match(L.t)
    need = len(re.sub(r'\s', '', L.t[:m0.end()])) if m0 else 0
    if m0 and re.search(r'[：:]\s*$', m0[0]) and L.t:
        need -= 1
    while i < len(raw):
        if raw[i] == '<':
            j = raw.find('>', i)
            i = j + 1 if j > 0 else len(raw)
            continue
        if raw[i] == '&':
            m = re.match(r'&#?\w+;', raw[i:])
            if m:
                plain += html.unescape(m[0]).replace('\xa0', '')
                i += len(m[0])
                continue
        ch = raw[i]
        if len(re.sub(r'\s', '', plain)) >= need and ch in '：:':
            return raw[i + 1:]
        if not ch.isspace():
            plain += ch
        i += 1
    # 沒有冒號：標題（English）之後直接接內文
    m = re.search(r'[）)】]', raw)
    return ''


SRC = {}   # 繁體內文 → (標題行或 None, 內文各行)，給 cn_body() 找簡體頁的同一段


def body_html(head, lines):
    """head：標題行（冒號後面的內文算進來），不要標題行就給 None。"""
    b = _body(split_head(head) if head else '', lines)
    SRC[b] = (head, lines)
    return b


def _body(first, lines):
    raw = (first + '<BR>' if first else '') + '<BR>'.join(x.raw for x in lines)
    raw = re.sub(r'<!\[[^>]*>|\[(?:if|endif)[^\]]*\]', '', BB.sub('', raw))
    b = B.clean(raw, True)
    while True:   # 開頭重寫一次的純英文標題（SCION OF TALMANDOR (PALADIN ARCHETYPE)）拿掉
        m = re.match(r'<p>.*?</p>', b)
        if not m or re.search(f'[{C}]', plain(m[0])) or m.end() == len(b):
            break
        b = b[m.end():]
    b = re.sub(r'^<p>((?:<[^>]+>)*)\s*[：:）)]\s*', r'<p>\1', b)
    return b


def plain(b):
    return B.text(b)


_cn = {}


def cn_body(body):
    """繁體內文對應的簡體原文；行數或長度對不上回 None。"""
    head, lines = SRC[body]
    pg = (head or lines[0]).pg
    if pg not in _cn:
        x = page_lines(pg, 'zh-cn') if (B.TREES['zh-cn'] / pg).exists() else []
        _cn[pg] = x if len(x) == len(lines_of(pg)) else None
    x = _cn[pg]
    if x is None:
        return None
    b = _body(split_head(x[head.ix]) if head else '', [x[L.ix] for L in lines])
    n, m = len(plain(b)), len(plain(body))
    return b if abs(n - m) <= max(3, m * 0.03) else None


_pages = {}


def lines_of(name):
    if name not in _pages:
        _pages[name] = page_lines(name)
    return _pages[name]


def load_pack(mod, pack):
    d = read_collection(str(DATA / 'modules' / mod / 'packs' / pack))
    its = [v for k, v in d.items() if k.startswith('!items!')]
    folders = [v['name'] for k, v in d.items() if k.startswith('!folders!')]
    n = Counter(v['name'] for v in its)
    for v in its:
        v['_key'] = v['_id'] if n[v['name']] > 1 else v['name']
        v['_en'] = en_plain(v['system']['description'].get('value'))
    return its, folders


def paren(name):
    m = re.match(r'^(.*?)\s*\(([^()]*(?:\([^()]*\))?[^()]*)\)\s*$', norm(name))
    return (m[1], m[2]) if m else (norm(name), '')


def toc_path(name):
    if B.TOC is None:
        B.TOC = B._toc()
    return '／'.join(x or '' for x in B.TOC.get(name, []))


_meta = {}


def meta_at(name, pos):
    """同 build_chm.page_meta()，但整頁只掃一次（一頁常有上百條，每條重掃太慢）。"""
    if name not in _meta:
        s = B.page(TREE, name)
        _meta[name] = ([(m.start(), html.unescape(m[0])) for m in B.URL.finditer(s)],
                       [(m.start(), t) for m in B.TRANS.finditer(s) if (t := B.clean_translator(m[1]))])
    urls, trs = _meta[name]

    def pick(a):
        before = [x for q, x in a if q < pos]
        return before[-1] if before else (a[0][1] if a else '')
    path = toc_path(name).split('／') if toc_path(name) else []
    return dict(url=pick(urls), translator=pick(trs), book='／'.join(B.TOC.get(name, [])[-2:]) if path else '')


class Out:
    def __init__(self, fname, label):
        self.fname, self.label, self.entries, self.ok, self.bad = fname, label, {}, [], []
        self.cn, self.cn_conv = {}, []   # 簡體版條目、從繁體轉字形的條目

    def take(self, v, zh, body, L, pg, aon, lead=''):
        meta = meta_at(pg, L.pos)
        self.entries[v['_key']] = {'name': f'{zh} {v["name"]}', 'description': lead + body + B.credit(meta, aon, body)}
        self.ok.append([v['name'], zh, pg, plain(body)[:160], v['_en'][:200]])
        s, c = B._TW2S.convert, cn_body(body)
        if c is None:
            self.cn_conv.append(v['name'])
            c = s(body)
        self.cn[v['_key']] = {'name': f'{s(zh)} {v["name"]}',
                              'description': s(lead) + c + s(B.credit(meta, aon, body))}

    def reject(self, v, why, zh='', pg='', t=''):
        self.bad.append([v['name'], why, zh, pg, t[:160], v['_en'][:200]])


def url(base, q):
    from urllib.parse import quote
    return base + quote(q)


def build(pages):
    arch, _ = load_pack('pf1e-archetypes', 'pf-archetypes')
    feats, _ = load_pack('pf1e-archetypes', 'pf-arch-features')
    race, _ = load_pack('pf-content', 'pf-racial-traits')
    trait, _ = load_pack('pf-content', 'pf-traits')

    index = defaultdict(list)          # 英文鍵 → [(頁, 行號)]
    for p in pages:
        for i, L in enumerate(lines_of(p)):
            if L.k:
                index[L.k].append((p, i))
                if ' - ' in L.en:
                    index[key(L.en.split(' - ')[-1])].append((p, i))
                    L.zh = re.split(r'\s*(?: - |[-—－]+)\s*', L.zh)[-1] or L.zh

    # ---------- 變體 ----------
    oa = Out('pf1e-archetypes.pf-archetypes.json', '職業變體')
    of = Out('pf1e-archetypes.pf-arch-features.json', '變體職業能力')
    arch_keys = {key(paren(v['name'])[1]) for v in arch}
    fby = defaultdict(list)
    for v in feats:
        b, a = paren(v['name'])
        fby[key(a)].append((b, v))
    done_feat = set()

    def section(p, i, feat_keys):
        ls = lines_of(p)
        h, j = ls[i], i + 1
        while j < len(ls):
            L = ls[j]
            if j <= i + 2 and len(L.t) < 70 and re.search(r'變體|Archetype', L.t, re.I):
                j += 1
                continue
            if L.k and L.solo and L.k != h.k and L.k not in feat_keys:
                if L.k in arch_keys and not re.search(r'[：:]', L.t):
                    break
                if L.sig == h.sig and (h.sig[1] or h.sig[0]) and not re.search(r'[：:]', L.t):
                    break
                if re.search(r'變體|進階職業|Archetype|Prestige', L.t) and len(L.t) < 70:
                    break
            elif not L.k and h.sig[1] and L.sig == h.sig and len(L.t) < 30 and not L.table and '：' not in L.t:
                break
            j += 1
        return j

    def feat_name_key(b):
        ks = [key(b), key(re.sub(r'\s*\((?:Ex|Su|Sp)\)\s*$', '', b))]
        ks.append(key(re.sub(r'^(?:Deed|Arcana|Hex|Talent|Rage Power|Discovery|Bardic Performance|Performance|Raging Song|Stare)s?:\s*', '', b)))
        return ks

    for v in arch:
        cls, name = paren(v['name'])
        k = key(name)
        fs = fby.get(k, [])
        # 兩個職業的變體同名時，能力要用職業分
        fs = [(b, f) for b, f in fs if not f['system']['associations'].get('classes') or
              any(cls.split(' ')[0] in c or c in cls for c in f['system']['associations']['classes'])]
        fk = {x for b, f in fs for x in feat_name_key(b)}
        cands = []
        for p, i in index.get(k, []):
            L = lines_of(p)[i]
            if not L.solo or len(L.t) > 90:
                continue
            j = section(p, i, fk)
            sec = lines_of(p)[i + 1:j]
            if not sec:
                continue
            got = len({x.k for x in sec if x.k in fk})
            zh_t = ' '.join(x.t for x in sec)
            n = len(re.findall(f'[{C}]', zh_t))
            czh = CLASS_ZH.get(cls, cls)
            cls_ok = czh in L.t or czh in toc_path(p) or czh in zh_t[:1500]
            why = verify(v['_en'], zh_t, True)
            a = nums(v['_en'])
            hit = len(a & nums(zh_t)) / len(a) if a else 0.5
            cls_ok = cls_ok or got >= 2 or (len(a) >= 4 and hit >= 0.75 and not why)
            cands.append(((not why, cls_ok, got, hit, -n), p, i, j, why, cls_ok))
        if not cands:
            oa.reject(v, 'CHM 找不到標題')
            for b, f in fs:
                if f['_id'] not in done_feat:
                    done_feat.add(f['_id'])
                    of.reject(f, 'CHM 找不到這個變體的標題')
            continue
        _, p, i, j, why, cls_ok = max(cands, key=lambda x: x[0])
        ls = lines_of(p)
        L, sec = ls[i], ls[i + 1:j]
        j2 = i + 1
        while j2 < len(ls) and not (ls[j2].k in arch_keys and ls[j2].solo and ls[j2].k != k and ls[j2].k not in fk):
            j2 += 1
        aon = url('https://aonprd.com/ArchetypeDisplay.aspx?FixedName=', f'{cls} {name}')
        if not cls_ok:
            why = '職業對不上（同名的別種東西）'
        if why:
            oa.reject(v, why, L.zh, p, L.t)
        else:
            oa.take(v, f'{CLASS_ZH.get(cls, cls)}（{L.zh}）', body_html(None, sec), L, p, aon)
        # ---------- 該變體的能力（節尾放寬到下一個變體標題）----------
        sec = ls[i + 1:max(j, j2)]
        for b, f in fs:
            if f['_id'] in done_feat:
                continue
            done_feat.add(f['_id'])
            if not cls_ok:
                of.reject(f, '變體那節的職業對不上', '', p)
                continue
            ks = feat_name_key(b)
            best = None
            for x, X in enumerate(sec):
                zh = X.zh
                if not (X.k and X.k in ks):
                    fx = FIXED_ZH.get(ks[0])
                    if not (fx and X.zhonly and fx.search(X.zhonly)):
                        continue
                    zh = X.zhonly
                enk = key(f['_en'])
                strong = len(re.findall(r'<(?:strong|b)>', f['system']['description'].get('value') or '')) > 1
                y = x + 1
                while y < len(sec):
                    Y = sec[y]
                    if Y.k and (Y.k in fk or not (Y.k in enk)):
                        break
                    if Y.zhonly and not strong:
                        break
                    y += 1
                body = body_html(X, sec[x + 1:y])
                w = verify(f['_en'], plain(body))
                # 太長：只留標題那行（後面多半是沒附英文的下一條）
                if w.startswith(('中文太長', '中文多出')) and split_head(X):
                    b2 = body_html(X, [])
                    if not verify(f['_en'], plain(b2)):
                        body, w = b2, ''
                if best is None or (best[2] and not w):
                    best = (zh, body, w, X)
                if not w:
                    break
            if not best:
                of.reject(f, '那一節裡找不到這條能力', '', p)
                continue
            zh, body, w, X = best
            if w:
                of.reject(f, w, zh, p, plain(body))
                continue
            m = re.search(r'<strong>Level</strong>\s*:?\s*([\d, ]+)', f['system']['description'].get('value') or '')
            lead = f'<p><strong>等級</strong>：{m[1].strip()}</p>' if m else ''
            of.take(f, f'{zh}（{L.zh}）', body, X, p, aon, lead)
    for v in feats:
        if v['_id'] not in done_feat:
            of.reject(v, '變體合集包沒有對應的變體')

    # ---------- 種族、背景共用的單條抽取 ----------
    def item_at(p, i, en):
        ls = lines_of(p)
        L, enk, j = ls[i], key(en), i + 1
        first = split_head(L)
        while j < len(ls) and j < i + 14:
            N = ls[j]
            if not FIELD.match(N.t):
                if (N.k and N.k not in enk or N.zhonly or (N.sig == L.sig and L.bold and N.bold)
                        or (len(N.t) < 16 and not re.search(r'[。，：]|^[．•·［\d+]', N.t))):
                    break
            j += 1
        body = body_html(L, ls[i + 1:j])
        w = verify(en, plain(body))
        if w and first:
            b2 = body_html(L, [])
            if not verify(en, plain(b2)):
                return b2, ''
        return body, w

    # ---------- 種族特性 ----------
    zh_race = defaultdict(set)
    races = B.load_tr(B.TR / 'pf1.races.json')['entries']
    for en, e in races.items():
        z = re.split(r'[（(]', e.get('name', ''))[0].strip()
        if re.search(f'[{C}]', z):
            zh_race[en].add(z)
    tags = {t for v in race for t in v['system'].get('tags') or []}
    for t in tags:                       # 種族名對照檔沒有的，從 CHM 標題補
        for p, i in index.get(key(t), []):
            if '種族' in toc_path(p) or '種族' in ' '.join(x.t for x in lines_of(p)[:6]):
                zh_race[t].add(lines_of(p)[i].zh)
    or_ = Out('pf-content.pf-racial-traits.json', '種族特性')
    all_zh = {z for s in zh_race.values() for z in s if len(z) > 1}

    trait_keys = {key(paren(v['name'])[0]) for v in trait}
    dens = {}

    def trait_page(p):
        if p not in dens:
            dens[p] = len({x.k for x in lines_of(p) if x.k in trait_keys})
        return dens[p] >= 5

    def sub_ok(p, i, sub):
        """亞種（Tiefling - Spitespawn）：往上找得到那個亞種的標題，而且中間沒有別的亞種。"""
        for x in reversed(lines_of(p)[max(0, i - 40):i]):
            if x.k == key(sub) or x.k == key(sub) + 's':
                return True
            if x.k in subs:
                return False
        return False
    subs = {key(paren(v['name'])[1].split(' - ')[1]) for v in race if ' - ' in paren(v['name'])[1]}

    def race_ctx(p, i, body):
        """這一條屬於哪些種族（中文名）。先看內文自己寫的，再往上找最近的種族標題，最後看目錄。"""
        out = {z for z in all_zh if re.search(rf'(?:特性的|特徵的|^){re.escape(z)}', body)}
        if out:
            return out, '內文'
        ls = lines_of(p)
        for q in range(i - 1, -1, -1):
            t = ls[q].t
            if len(t) < 40:
                h = {z for z in all_zh if re.match(rf'^[\s●•◆★*·]*{re.escape(z)}(?:$|[\s（(A-Za-z]|種族|替換|可選)', t)}
                if h:
                    return h, '小標'
        path = toc_path(p)
        return {z for z in all_zh if z in path}, '目錄'

    for v in race:
        b, q = paren(v['name'])
        tg = (v['system'].get('tags') or [q or ''])[0]
        want = zh_race.get(tg, set())
        cands, seen = [], None
        for p, i in index.get(key(b), []) + index.get(key(b) + key(tg) + 's', []):
            L = lines_of(p)[i]
            body, w = item_at(p, i, v['_en'])
            ctx, how = race_ctx(p, i, plain(body))
            ctx |= {z for z in want if L.t.startswith(z)}
            fit = bool(want & ctx)
            if tg == 'Race Builder':
                fit = len(re.findall(r'\dRP', B.page(TREE, p))) + len(re.findall(r'\d\s*RP', ' '.join(x.t for x in lines_of(p)))) > 20
            if fit and ' - ' in q and not sub_ok(p, i, q.split(' - ')[1]):
                w = w or '亞種對不上'
            if not fit:
                w = f'種族對不上（要 {tg}，該處是 {"、".join(sorted(ctx)[:3]) or "看不出"}）'
            a = nums(v['_en'])
            hit = len(a & nums(plain(body))) / len(a) if a else 0
            c = ((not w, fit, hit, '種族' in toc_path(p)), body, w, L, p)
            if seen is None or c[0] > seen[0]:
                seen = c
        if not seen:
            or_.reject(v, 'CHM 找不到標題')
        elif seen[2]:
            or_.reject(v, seen[2], seen[3].zh, seen[4], plain(seen[1]))
        else:
            _, body, _, L, p = seen
            rz = '種族構建' if tg == 'Race Builder' else next(iter(sorted(want, key=lambda z: (len(z), z))), tg)
            nm = f'{L.zh}（{rz}）' if q else L.zh
            or_.take(v, nm, body, L, p, url('https://aonprd.com/RacesDisplay.aspx?ItemName=', tg),
                     '' if tg == 'Race Builder' else f'<p><strong>種族</strong>：{rz}</p>')

    # ---------- 背景特性 ----------
    ot = Out('pf-content.pf-traits.json', '背景特性')
    for v in trait:
        b, q = paren(v['name'])
        seen = None
        for p, i in index.get(key(b), []):
            L = lines_of(p)[i]
            body, w = item_at(p, i, v['_en'])
            t = plain(body)
            path = toc_path(p)
            is_tr = trait_page(p) or '背景加值' in t or '背景' in L.t or bool(re.search(r'背景|特徵', path)) or '本職技能' in t
            if not is_tr:
                w = '看不出是背景特性（同名的別種東西）'
            elif re.search(r'職業|變體|專長', path) and '背景' not in path and '背景' not in t:
                w = '看不出是背景特性（同名的別種東西）'
            a = nums(v['_en'])
            hit = len(a & nums(t)) / len(a) if a else 0
            c = ((not w, is_tr, hit, '背景' in path), body, w, L, p)
            if seen is None or c[0] > seen[0]:
                seen = c
        if not seen:
            ot.reject(v, 'CHM 找不到標題')
        elif seen[2]:
            ot.reject(v, seen[2], seen[3].zh, seen[4], plain(seen[1]))
        else:
            _, body, _, L, p = seen
            ot.take(v, L.zh, body, L, p, url('https://aonprd.com/TraitDisplay.aspx?ItemName=', b))
    return [oa, of, or_, ot]


def tsv(path, head, rows):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f, delimiter='\t')
        w.writerow(head)
        w.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    t0 = time.time()
    root = B.TREES[TREE]
    pages = sorted(p.name for p in root.glob('*.htm*'))
    from multiprocessing import Pool
    with Pool(4) as pool:   # 解析兩千多頁最花時間，分四份跑
        _pages.update(zip(pages, pool.map(page_lines, pages, chunksize=40)))
    print(f'解析完 {time.time() - t0:.0f} 秒')
    outs = build(pages)
    print(f'比對完 {time.time() - t0:.0f} 秒')
    ok, bad = [], []
    for o in outs:
        n = len(o.ok) + len(o.bad)
        print(f'{o.label}：收 {len(o.ok)}／{n}；簡體 {len(o.cn)} 條，其中 {len(o.cn_conv)} 條從繁體轉字形')
        for w, c in Counter(re.sub(r'（.*', '', x[1]) for x in o.bad).most_common():
            print(f'    沒收 {c:>5}  {w}')
        ok += [[o.label] + x for x in o.ok]
        bad += [[o.label] + x for x in o.bad]
        if not a.dry:
            B.save_tr(B.TR / o.fname, {'label': o.label, 'entries': dict(sorted(o.entries.items()))})
            if B.OUT_CN.parent.exists():
                B.save_tr(B.OUT_CN / o.fname, {'label': B._TW2S.convert(o.label), 'entries': dict(sorted(o.cn.items()))},
                          ref=B.TR / o.fname)
    if not a.dry:
        tsv(HERE / '審核' / '四包-收錄.tsv', ['包', '英文', '中文', 'CHM頁', '中文內文開頭', '英文原文開頭'], ok)
        tsv(HERE / '審核' / '四包-待核.tsv', ['包', '英文', '沒收的原因', 'CHM中文', 'CHM頁', '中文內文開頭', '英文原文開頭'], bad)


if __name__ == '__main__':
    main()
