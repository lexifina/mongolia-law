"""Status note for the Constitution of Mongolia: the 1999 amendment annulled in 2000 and re-adopted.

    python tools/constitution/append.py --src DIR [--commit]

Reads the official consolidated text on legalinfo.mn (https://legalinfo.mn/mn/detail?lawId=367; downloaded into
DIR if missing), finds its own amendment notes that record the annulment (Үндсэн хуулийн цэцийн 2000 оны 11 дүгээр
сарын 29-ний өдрийн 02 дугаар тогтоол) and writes constitution/1992/367/notes.json: one status entry for the
amendment of 24 December 1999 (annulled 2000-11-29, the provisions re-adopted by the amendment of 14 December 2000)
and, as notes, each distinct official note sentence that mentions the annulment. The folder has no README, so no
README line is added. Standard library only.

--history: dated versions of the Constitution of Mongolia, 1992 to the current text.

    python tools/constitution/append.py --history --src DIR [--base REV] [--commit]

Reads from legalinfo.mn (downloaded into DIR if missing): the original text of 1992 (the "Анхны эх" tab of
https://legalinfo.mn/mn/detail?lawId=367) and the five amending laws listed in its "Нэмэлт өөрчлөлт" tab (lawId 100664,
100663, 17944506369142, 17944507507952, 17944507425892, read through https://legalinfo.mn/mn/additionalLaw), plus the
transition law of 31 May 2023 (lawId 16759483116721) that sets the in-force day of the 2023 amendment.
Builds each version by applying the amending laws provision by provision to the original text, checks that every
changed provision equals the amending law's words and that the last built version equals the current consolidated
text (editorial notes, orthography and letter case aside), then writes constitution/1992/367/ for each version and,
with --commit, makes one commit per in-force day, oldest first. The last commit restores the current consolidated
text unchanged. Versions hold the law's own words only; the editorial notes of the consolidation come back with the
last commit. Standard library only.
"""
import html, json, os, re, subprocess, sys, time, unicodedata, urllib.parse, urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
URL = 'https://legalinfo.mn/mn/detail?lawId=367'


def main():
    src = sys.argv[sys.argv.index('--src') + 1]
    path = os.path.join(src, 'legalinfo-367.html')
    if not os.path.exists(path):
        with urllib.request.urlopen(urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'}), timeout=90) as r:
            open(path, 'wb').write(r.read())
    t = open(path, encoding='utf-8').read()
    s = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<(script|style)\b.*?</\1>', ' ', t, flags=re.S))))
    found = sorted(set(m.group(0).strip() for m in re.finditer(r'/[^/]{0,600}?цэцийн[^/]{0,400}/', s, re.I)))
    assert found, 'no annulment notes found'
    notes = [{'provision': 'see note', 'note': n.strip('/ '), 'source': URL} for n in found]
    data = {'status': [{'provision': 'Нэмэлт, өөрчлөлт of 24 December 1999 (Монгол Улсын Үндсэн хуульд оруулсан нэмэлт, өөрчлөлт)',
                        'state': 'annulled', 'by': 'Үндсэн хуулийн цэцийн 2000 оны 11 дүгээр сарын 29-ний өдрийн 02 дугаар тогтоол; '
                        'the provisions were re-adopted by the amendment of 14 December 2000',
                        'date': '2000-11-29', 'source': URL}], 'notes': notes}
    out = os.path.join(ROOT, 'constitution', '1992', '367', 'notes.json')
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, 'w', encoding='utf-8', newline='\n') as f:
        f.write(json.dumps(data, ensure_ascii=False, indent=2) + '\n')
    print(len(notes), 'notes')
    if '--commit' in sys.argv:
        env = dict(os.environ, GIT_AUTHOR_NAME='Үндсэн хуулийн цэц', GIT_AUTHOR_EMAIL='tsets-2000-02@legalinfo.mn.invalid',
                   GIT_AUTHOR_DATE='2000-11-29T12:00:00+0800', GIT_COMMITTER_NAME='Lexifina',
                   GIT_COMMITTER_EMAIL='mongolia-law@lexifina.com')
        env.pop('GIT_COMMITTER_DATE', None)
        msg = ('Үндсэн хууль: 1999 оны нэмэлт, өөрчлөлтийг хүчингүй болгосон тэмдэглэл (notes.json)\n\nThe 24 December 1999 '
               'amendment was annulled by Constitutional Court (Tsets) resolution No. 02 of 29 November 2000 and its '
               'provisions re-adopted on 14 December 2000, as the official consolidation notes.\n\n'
               'In-force: 2000-11-29\nSource: %s\nKind: documentation\n' % URL)
        git = ['git', '-C', ROOT, '-c', 'user.name=Lexifina', '-c', 'user.email=mongolia-law@lexifina.com']
        subprocess.run(git + ['add', '--sparse', 'constitution/1992/367/notes.json', 'tools/constitution/append.py'], check=True)
        subprocess.run(git + ['commit', '-q', '-m', msg], check=True, env=env)


DIR = os.path.join(ROOT, 'constitution', '1992', '367')
BASE = 'https://legalinfo.mn/mn/'
UA = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
LAWS = {'1999': '100664', '2000': '100663', '2019': '17944506369142', '2022': '17944507507952',
        '2023': '17944507425892', '2023t': '16759483116721'}


def get(src, name, url, data=None):
    path = os.path.join(src, name)
    if not os.path.exists(path):
        req = urllib.request.Request(url, data=urllib.parse.urlencode(data).encode() if data else None, headers=UA)
        with urllib.request.urlopen(req, timeout=90) as r:
            open(path, 'wb').write(r.read())
        time.sleep(1)
    return open(path, encoding='utf-8').read()


def text_lines(t):
    t = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', '', t)
    t = re.sub(r'(?i)<br\s*/?>|</p>|</div>|</h\d>|</tr>|</li>', '\n', t)
    t = html.unescape(re.sub(r'<[^>]+>', '', t)).replace('\xa0', ' ')
    out = []
    for x in t.split('\n'):
        x = re.sub(r'\s+', ' ', x).strip()
        x = re.sub(r'^Хэвлэх(?=\S)', '', x)
        if x:
            out.append(x)
    return out


def law(src, key):
    t = get(src, 'ad-%s.json' % LAWS[key], BASE + 'additionalLaw', {'lawId': LAWS[key], 'type': '1'})
    try:
        t = json.loads(t)['Html']
    except ValueError:
        pass
    return text_lines(t)


def fmt(l):
    """Repository line format: '1.text', '1/text', headings end in 'зүйл.'"""
    l = l.replace('#_1 _#', '¹').replace('“', '"').replace('”', '"')
    l = re.sub(r'^(\d+)([./])\s+', r'\1\2', l)
    return re.sub(r'(^\S+(?: \S+){0,3}) зүйл$', r'\1 зүйл.', l)


def is_head(l):
    return bool(re.match(r'^[^\d"/(-][^,.:;]*зүйл\.?$', l)) and len(l.split()) <= 4


def original(src):
    t = get(src, 'legalinfo-367.html', BASE + 'detail?lawId=367')
    a = t.index('id="active-tab-10"'); b = t.index('id="active-tab-2"', a)
    lines = text_lines(t[a:t.rindex('<div', a, b)])
    lines = lines[lines.index('Монголын ард түмэн бид:'):]
    files, cur, pend, n = {'ehlel.md': []}, 'ehlel.md', [], 0
    for l in lines:
        if 'БҮЛЭГ' in l or (pend or cur != 'ehlel.md') and l.isupper() and len(l) < 80 and not l[0].isdigit():
            pend.append(l); continue
        if is_head(l):
            n += 1; cur = 'zuil-%d.md' % n
            files[cur] = pend + [fmt(l)]; pend = []
        elif files[cur] and re.match(r'^[а-яёөү]', l) and not re.search(r'[.;:,!]$', files[cur][-1]):
            files[cur][-1] += ' ' + l   # a line broken inside a sentence
        else:
            files[cur].append(fmt(l))
    assert n == 70 and not pend, n
    return files


def quote(lines, marker, occ=0):
    """Lines quoted after an amending law's item marker (e.g. '2/Гучин есдүгээр зүйлийн 2 дахь хэсэгт:')."""
    i = [k for k, l in enumerate(lines) if re.sub(r'^(\d+/)\s*', r'\1', l) == marker][occ]
    out = []
    for l in lines[i + 1:]:
        if re.match(r'^\d+/\s*\S.*:$', l) or is_head(l) and not l.startswith('"'):
            break   # next item or next article of the amending law (some quotes are left unclosed)
        out.append(l)
        if re.search(r'["”]$', l):
            break
    out[0] = re.sub(r'^["“]', '', out[0]); out[-1] = re.sub(r'["”]$', '', out[-1])
    return [fmt(l) for l in out]


def inline(lines, start, pat):
    l = next(l for l in lines if l.startswith(start))
    return re.findall(pat, l)


class Text:
    def __init__(self, files):
        self.f = {k: list(v) for k, v in files.items()}
        self.changed = []   # (file, label, expected lines)

    def span(self, f, h, z=None):
        L = self.f[f]
        hs = [i for i, l in enumerate(L) if re.match(r'^%s\.' % h, l)]
        assert len(hs) == 1, (f, h, hs)
        a = hs[0]; e = next((i for i in range(a + 1, len(L)) if re.match(r'^\d+\.', L[i])), len(L))
        if z is None:
            return a, e
        zs = [i for i in range(a, e) if re.match(r'^%s/' % z, L[i])]
        assert len(zs) == 1, (f, h, z, zs)
        b = zs[0]; return b, next((i for i in range(b + 1, e) if re.match(r'^\d+/', L[i])), e)

    def replace(self, f, h, new, z=None):
        a, e = self.span(f, h, z); self.f[f][a:e] = new; self.changed.append((f, (h, z), new))

    def add(self, f, h, new):
        L = self.f[f]
        after = [i for i, l in enumerate(L) if re.match(r'^(\d+)\.', l) and int(l.split('.')[0]) < int(h)]
        a = self.span(f, max(int(L[i].split('.')[0]) for i in after))[1]
        assert not any(re.match(r'^%s\.' % h, l) for l in L), (f, h)
        L[a:a] = new; self.changed.append((f, (h, None), new))

    def article(self, f, new):
        L = self.f.get(f, [])
        k = next((i for i, l in enumerate(L) if is_head(l)), len(L))
        self.f[f] = L[:k] + new; self.changed.append((f, ('article', None), new))

    def edit(self, f, h, z, old, new):
        a, e = self.span(f, h, z)
        s = '\n'.join(self.f[f][a:e]); assert s.count(old) == 1, (f, h, z, old)
        self.f[f][a:e] = s.replace(old, new).split('\n')
        self.changed.append((f, (h, z), self.f[f][a:e]))

    def repeal(self, f, h, z=None):
        a, e = self.span(f, h, z); del self.f[f][a:e]; self.changed.append((f, (h, z), None))

    def verify(self):
        ok = 0
        for f, (h, z), new in self.changed:
            if new is None:
                ok += 1 if h not in [l.split('.')[0] for l in self.f[f]] or z else 0
                continue
            s = '\n'.join(self.f[f])
            ok += ('\n'.join(new) in s)
        return ok, len(self.changed)


def build(src):
    o = original(src)
    v = []   # (in-force, key, files, ok/total)
    v.append(('1992-02-12', '1992', o, (0, 0)))
    for key in ('1999', '2000'):
        L = law(src, key); t = Text(o)
        t.edit('zuil-22.md', 2, None, t.f['zuil-22.md'][t.span('zuil-22.md', 2)[1] - 1],
               t.f['zuil-22.md'][t.span('zuil-22.md', 2)[1] - 1] + ' ' + quote(L, '1/Хорин хоёрдугаар зүйлийн 2 дахь хэсэгт:')[0])
        a, e = t.span('zuil-39.md', 2)
        t.edit('zuil-39.md', 2, None, t.f['zuil-39.md'][e - 1],
               t.f['zuil-39.md'][e - 1] + ' ' + quote(L, '2/Гучин есдүгээр зүйлийн 2 дахь хэсэгт:')[0])
        t.replace('zuil-24.md', 1, quote(L, '1/Хорин дөрөвдүгээр зүйлийн 1 дэх хэсэг:'))
        t.replace('zuil-27.md', 2, quote(L, '2/Хорин долдугаар зүйлийн 2 дахь хэсэг:'))
        t.replace('zuil-27.md', 6, quote(L, '3/Хорин долдугаар зүйлийн 6 дахь хэсэг:'))
        t.replace('zuil-29.md', 1, quote(L, '4/Хорин есдүгээр зүйлийн 1 дэх хэсэг:'))
        t.replace('zuil-33.md', 1, quote(L, '5/Гучин гуравдугаар зүйлийн 1 дэх хэсгийн 2:'), z=2)
        v.append(('1999-12-24' if key == '1999' else '2000-12-14', key, t.f, t.verify()))
        if key == '1999':
            v.append(('2000-11-29', 'tsets', o, (0, 0)))
    t = Text(v[-1][2]); L = law(src, '2019')
    t.f['zuil-19-1.md'] = []
    t.article('zuil-19-1.md', quote(L, '1/Арван ес#_1 _#дүгээр зүйл:'))
    q = quote(L, '2/Хорин хоёрдугаар зүйлийн 3, 4 дэх хэсэг:'); t.add('zuil-22.md', 3, q[:1]); t.add('zuil-22.md', 4, q[1:])
    t.add('zuil-27.md', 7, quote(L, '3/Хорин долдугаар зүйлийн 7 дахь хэсэг:'))
    t.add('zuil-49.md', 6, quote(L, '4/Дөчин есдүгээр зүйлийн 6 дахь хэсэг:'))
    s16, s29 = inline(L, 'Монгол Улсын Үндсэн хуулийн Хорин тавдугаар зүйлийн 1 дэх хэсгийн 16', r'"([^"]+)"')
    a, e = t.span('zuil-25.md', 1, 16); first = t.f['zuil-25.md'][a].split('. ', 1)[0] + '.'
    t.edit('zuil-25.md', 1, 16, first, first + ' ' + s16)
    a, e = t.span('zuil-29.md', 3); head = re.match(r'^3\.', t.f['zuil-29.md'][a]).group(0)
    t.edit('zuil-29.md', 3, None, head, head + s29 + ' ')
    for m, f, h, z in [('1/Зургадугаар зүйлийн 2 дахь хэсэг:', 'zuil-6.md', 2, None),
                       ('2/Хорин нэгдүгээр зүйлийн 4 дэх хэсэг:', 'zuil-21.md', 4, None),
                       ('3/Хорин хоёрдугаар зүйлийн 2 дахь хэсэг:', 'zuil-22.md', 2, None),
                       ('4/Хорин тавдугаар зүйлийн 1 дэх хэсгийн 7 дахь заалт:', 'zuil-25.md', 1, 7),
                       ('5/Хорин зургадугаар зүйлийн 1 дэх хэсэг:', 'zuil-26.md', 1, None),
                       ('6/Хорин долдугаар зүйлийн 6 дахь хэсэг:', 'zuil-27.md', 6, None),
                       ('7/Хорин наймдугаар зүйлийн 2 дахь хэсэг:', 'zuil-28.md', 2, None),
                       ('8/Гучдугаар зүйлийн 2 дахь хэсэг:', 'zuil-30.md', 2, None),
                       ('9/Гучин гуравдугаар зүйлийн 4 дэх хэсэг:', 'zuil-33.md', 4, None),
                       ('13/Дөчин наймдугаар зүйлийн 1 дэх хэсэг:', 'zuil-48.md', 1, None),
                       ('14/Дөчин есдүгээр зүйлийн 5 дахь хэсэг:', 'zuil-49.md', 5, None),
                       ('16/Тавин есдүгээр зүйлийн 2 дахь хэсэг:', 'zuil-59.md', 2, None)]:
        t.replace(f, h, quote(L, m), z=z)
    q = quote(L, '15/Тавин долдугаар зүйлийн 2, 3 дахь хэсэг:')
    t.replace('zuil-57.md', 2, q[:2]); t.replace('zuil-57.md', 3, q[2:])
    for m, f in [('10/Гучин есдүгээр зүйл:', 'zuil-39.md'), ('11/Дөчин гуравдугаар зүйл:', 'zuil-43.md'),
                 ('12/Дөчин дөрөвдүгээр зүйл:', 'zuil-44.md')]:
        t.article(f, quote(L, m))
    (o6, n6, o27, n27), = inline(L, 'Монгол Улсын Үндсэн хуулийн Хорин тавдугаар зүйлийн 1 дэх хэсгийн 6',
                                 r'"([^"]+)" гэснийг "([^"]+)" гэж, .*"([^"]+)" гэснийг "([^"]+)" гэж')
    t.edit('zuil-25.md', 1, 6, o6, n6); t.edit('zuil-27.md', 2, None, o27, n27)
    assert inline(L, 'Монгол Улсын Үндсэн хуулийн Гучин нэгдүгээр зүйлийн 7 дахь хэсэг, Гучин гуравдугаар зүйлийн 1 дэх хэсгийн 2 дахь заалтыг', r'хүчингүй')
    t.repeal('zuil-31.md', 7); t.repeal('zuil-33.md', 1, 2)
    v.append(('2020-05-25', '2019', t.f, t.verify()))
    t = Text(t.f); L = law(src, '2022')
    s, = inline(L, 'Монгол Улсын Үндсэн хуулийн Гучин есдүгээр зүйлийн 1', r'"\.\.\. ([^"]+)" гэснийг хүчингүй')
    t.edit('zuil-39.md', 1, None, ' ' + s, '')
    v.append(('2022-08-25', '2022', t.f, t.verify()))
    t = Text(t.f); L = law(src, '2023')
    t.replace('zuil-21.md', 1, quote(L, 'Монгол Улсын Үндсэн хуулийн Хорин нэгдүгээр зүйлийн 1 дэх хэсгийг доор дурдсанаар өөрчлөн найруулсугай:'))
    T = law(src, '2023t')
    assert any('2024 оны 01 дүгээр сарын 01-ний өдрөөс эхлэн' in l for l in T)
    v.append(('2024-01-01', '2023', t.f, t.verify()))
    return v


# spellings in which the consolidated text differs from the original or amending law as published
VARIANTS = [('санхүүжинэ', 'санхүүжнэ'), ('аюулгүй', 'аюлгүй')]


def canon(files):
    """Comparison form: editorial notes, repealed-paragraph stubs and text the consolidation keeps struck out are
    dropped; orthography (ъ/ь), letter case, spacing and the letter З for 3 are normalised."""
    out = {}
    for f, L in files.items():
        r = []
        for l in L:
            if re.match(r'^(\d+[./])?\s*/.*/\s*$', l):
                continue
            l = re.sub(r'^З\.', '3.', l).replace(' Ерөнхий сайд болон Засгийн газрын дөрвөөс илүүгүй гишүүн Улсын Их Хурлын гишүүний албан тушаалыг хавсарч болно.', '')
            l = re.sub(r'(?<=\d, )З(?= )', '3', unicodedata.normalize('NFC', l))
            for a, b in VARIANTS:
                l = l.replace(a, b)
            l = re.sub(r'([.,;:])\s*', r'\1 ', fmt(l)).replace('ъ', 'ь').lower()
            l = re.sub(r'\s+', ' ', l).strip()
            r.append(re.sub(r'^(\d+[./])\s+', r'\1', l))
        out[f] = r
    return out


AUTHORS = {
    '1992': ('Монгол Улсын Үндсэн хууль (1992-01-13)', 'undsen-huuli-1992-01-13'),
    '1999': ('Монгол Улсын Үндсэн хуульд оруулсан нэмэлт, өөрчлөлт (1999-12-24)', 'nemelt-oorchlolt-1999-12-24'),
    'tsets': ('Үндсэн хуулийн цэц', 'tsets-2000-02'),
    '2000': ('Монгол Улсын Үндсэн хуульд оруулсан нэмэлт, өөрчлөлт (2000-12-14)', 'nemelt-oorchlolt-2000-12-14'),
    '2019': ('Монгол Улсын Үндсэн хуульд оруулсан нэмэлт, өөрчлөлт (2019-11-14)', 'nemelt-oorchlolt-2019-11-14'),
    '2022': ('Монгол Улсын Үндсэн хуульд оруулсан өөрчлөлт (2022-08-25)', 'oorchlolt-2022-08-25'),
    '2023': ('Монгол Улсын Үндсэн хуульд оруулсан өөрчлөлт (2023-05-31)', 'oorchlolt-2023-05-31'),
}
SUBJECT = {
    '1992': 'Үндсэн хууль: 1992 оны анхны эх',
    '1999': 'Үндсэн хууль: 1999 оны 12 дугаар сарын 24-ний нэмэлт, өөрчлөлт',
    'tsets': 'Үндсэн хууль: 1999 оны нэмэлт, өөрчлөлтийг Үндсэн хуулийн цэц хүчингүй болгосон (1992 оны эх)',
    '2000': 'Үндсэн хууль: 2000 оны 12 дугаар сарын 14-ний нэмэлт, өөрчлөлт',
    '2019': 'Үндсэн хууль: 2019 оны 11 дүгээр сарын 14-ний нэмэлт, өөрчлөлт',
    '2022': 'Үндсэн хууль: 2022 оны 8 дугаар сарын 25-ны өөрчлөлт',
    '2023': 'Үндсэн хууль: 2023 оны 5 дугаар сарын 31-ний өөрчлөлт',
}
BODY = {
    '1992': 'The Constitution of Mongolia as adopted on 13 January 1992, in force from 12:00 on 12 February 1992 '
            '(its Article 70.2). Text of the original ("Анхны эх") published on legalinfo.mn.',
    '1999': 'The amendment of 24 December 1999 (Төрийн мэдээлэл 1999 No. 59), in force from its adoption by its own '
            'third article: Articles 22.2 and 39.2 extended; 24.1, 27.2, 27.6, 29.1 and 33.1.2 reworded.',
    'tsets': 'Constitutional Court (Tsets) resolution No. 02 of 29 November 2000 annulled the amendment of 24 December '
             '1999 (noted on the amending law itself), so the 1992 wording applies again.',
    '2000': 'The amendment of 14 December 2000 (Төрийн мэдээлэл 2000 No. 47), in force from its adoption by its own '
            'third article; it re-adopts the wording of the 1999 amendment.',
    '2019': 'The amendment of 14 November 2019, in force from 12:00 on 25 May 2020 by its sixth article: Article '
            '19¹ and 22.3, 22.4, 27.7, 49.6 added; sentences added to 25.1.16 and 29.3; 6.2, 21.4, 22.2, 25.1.7, 26.1, '
            '27.6, 28.2, 30.2, 33.4, Articles 39, 43, 44, 48.1, 49.5, 57.2, 57.3 and 59.2 reworded; words changed in '
            '25.1.6 and 27.2; 31.7 and 33.1.2 repealed.',
    '2022': 'The amendment of 25 August 2022, in force from that day by its second article: the second sentence of '
            'Article 39.1 repealed.',
    '2023': 'The amendment of 31 May 2023, Article 21.1 reworded; in force from 1 January 2024 by article 1 of the '
            'law of the same day on the transition to it (https://legalinfo.mn/mn/detail?lawId=16759483116721). '
            'This commit restores the consolidated text with the publisher\'s notes.',
}


def history_main():
    src = sys.argv[sys.argv.index('--src') + 1]
    base = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else 'HEAD'
    rel = 'constitution/1992/367/'
    show = lambda f: subprocess.run(['git', '-C', ROOT, 'show', '%s:%s%s' % (base, rel, f)], capture_output=True,
                                    check=True).stdout.decode('utf-8')
    order = [l for l in show('index.txt').split('\n') if l.strip()]
    cur = {f: show(f).split('\n')[:-1] for f in order}
    head = cur['ehlel.md'][:3]
    v = build(src)
    for d, k, files, (ok, n) in v:
        print(d, k, '%d/%d changed provisions equal the amending text' % (ok, n))
        assert ok == n
    assert v[2][2] == v[0][2]
    last = dict(v[-1][2]); last['ehlel.md'] = head + last['ehlel.md']
    a, b = canon(last), canon(cur)
    same = sum(a.get(f) == b[f] for f in b)
    print('last version equals the current text: %d/%d files' % (same, len(b)))
    assert same == len(b) and set(a) == set(b)
    if '--commit' not in sys.argv:
        return
    git = ['git', '-C', ROOT, '-c', 'user.name=Lexifina', '-c', 'user.email=mongolia-law@lexifina.com']
    t0 = int(time.time())
    for i, (d, k, files, _) in enumerate(v):
        if k == '2023':
            subprocess.run(['git', '-C', ROOT, 'checkout', base, '--', rel], check=True)
        else:
            for f in order:
                p = os.path.join(DIR, f)
                if f in files:
                    with open(p, 'w', encoding='utf-8', newline='\n') as fh:
                        fh.write('\n'.join((head if f == 'ehlel.md' else []) + files[f]) + '\n')
                elif os.path.exists(p):
                    os.remove(p)
            with open(os.path.join(DIR, 'index.txt'), 'w', encoding='utf-8', newline='\n') as fh:
                fh.write(''.join(f + '\n' for f in order if f in files))
        url = BASE + 'detail?lawId=' + {'1992': '367', 'tsets': '367'}.get(k, LAWS.get(k, ''))
        name, mail = AUTHORS[k]
        kind = 'constitution' if k in ('1992', 'tsets') else 'amendment'
        msg = '%s\n\n%s\n\nIn-force: %s\nSource: %s\nKind: %s\n' % (SUBJECT[k], BODY[k], d, url, kind)
        env = dict(os.environ, GIT_AUTHOR_NAME=name, GIT_AUTHOR_EMAIL=mail + '@legalinfo.mn.invalid',
                   GIT_AUTHOR_DATE=d + 'T12:00:00+0800', GIT_COMMITTER_NAME='Lexifina',
                   GIT_COMMITTER_EMAIL='mongolia-law@lexifina.com', GIT_COMMITTER_DATE='@%d +0000' % (t0 + i))
        paths = [rel]
        subprocess.run(git + ['add', '--sparse', '-A'] + paths, check=True)
        subprocess.run(git + ['commit', '-q', '-m', msg], check=True, env=env)


if __name__ == '__main__':
    history_main() if '--history' in sys.argv else main()
