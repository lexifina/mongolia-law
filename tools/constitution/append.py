"""Status note for the Constitution of Mongolia: the 1999 amendment annulled in 2000 and re-adopted.

    python tools/constitution/append.py --src DIR [--commit]

Reads the official consolidated text on legalinfo.mn (https://legalinfo.mn/mn/detail?lawId=367; downloaded into
DIR if missing), finds its own amendment notes that record the annulment (Үндсэн хуулийн цэцийн 2000 оны 11 дүгээр
сарын 29-ний өдрийн 02 дугаар тогтоол) and writes constitution/1992/367/notes.json: one status entry for the
amendment of 24 December 1999 (annulled 2000-11-29, the provisions re-adopted by the amendment of 14 December 2000)
and, as notes, each distinct official note sentence that mentions the annulment. The folder has no README, so no
README line is added. Standard library only.
"""
import html, json, os, re, subprocess, sys, urllib.request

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


if __name__ == '__main__':
    main()
