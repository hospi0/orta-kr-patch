# -*- coding: utf-8 -*-
r"""번역 전수 점검 (2026-12-16, 하스피 «오르타도 전체적인 번역 점검하자») — 보고만, 고치지 않는다.
  콩커 Xbox tools/qa.py 를 오르타 형식으로 옮김: trans/corpus.json(jp) + trans/ko.json · trans/xbe_corpus.json + trans/xbe_ko.json
  C:/claude/utils/kiwi-venv/Scripts/python tools/qa.py [--test]
  결과: work/review/qa_<항목>.tsv + 요약 · 고유명사 표(가타카나 낱말 → 함께 나온 한글 낱말) work/review/qa_이름표.tsv
  항목: 미번역 · 남은 일본어 · 토큰($c숫자 $w숫자4) · 부호 뒤 공백 · 조사 받침 · 붙여 쓴 띄어쓰기 · 줄 수 · 같은 원문 다른 번역"""
import collections, io, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding='utf-8')
OUT = os.path.join(ROOT, 'work', 'review')
SP = '\u00a0'                                         # 번역문 띄어쓰기(한글 전용 공백)
PUNCT = ',.!?;:…~！？、。'
TOK = re.compile(r'\$c\d|\$w\d{4}')
Z = {'은': 1, '는': 0, '을': 1, '를': 0, '과': 1, '와': 0, '이': 1, '가': 0, '이랑': 1, '랑': 0, '이나': 1,
     '이란': 1, '란': 0, '이라는': 1, '라는': 0, '이라고': 1, '라고': 0, '이라면': 1, '라면': 0, '이라도': 1, '라도': 0,
     '이야': 1, '야': 0, '이에요': 1, '예요': 0, '이었': 1, '였': 0}
RO = {'으로': 1, '으로는': 1, '으로도': 1, '으로만': 1, '로': 0, '로는': 0, '로도': 0, '로만': 0}


def jong(ch): return (ord(ch) - 0xAC00) % 28 if '가' <= ch <= '힣' else None


def josa_bad(n, j):
    b = jong(n[-1])
    if b is None: return False
    if j in RO: return (b in (0, 8)) if RO[j] else (b not in (0, 8))
    if j.startswith('이') and len(j) > 1 and n.endswith('이'): return False
    return bool(b) != bool(Z[j])


def load():
    rows = []                                           # (id, jp, ko)
    co = json.load(io.open(os.path.join(ROOT, 'trans', 'corpus.json'), encoding='utf-8'))
    ko = json.load(io.open(os.path.join(ROOT, 'trans', 'ko.json'), encoding='utf-8'))
    for f, items in co.items():
        k = ko.get(f, {})
        for it in items:
            rows.append(('%s#%d' % (os.path.basename(f), it['idx']), it['jp'], k.get(str(it['idx']), '')))
    xc = json.load(io.open(os.path.join(ROOT, 'trans', 'xbe_corpus.json'), encoding='utf-8'))
    xk = json.load(io.open(os.path.join(ROOT, 'trans', 'xbe_ko.json'), encoding='utf-8'))
    for it in xc:
        rows.append(('xbe@%d' % it['off'], it['jp'], xk.get(str(it['off']), '')))
    return rows


def main():
    from kiwipiepy import Kiwi
    kw = Kiwi()
    test = '--test' in sys.argv
    rows = load()
    if test:
        rows += [('test#%d' % i, j, k) for i, (j, k) in enumerate([
            ('', '오르타은 간다'), ('', '돈를 줘'), ('', '우유을 쏟았어'), ('', '나는집에간다'), ('$c0あ', '빨강'),
            ('', '남은 ひらがな'), ('', '좋아！ 가자'), ('あ', '')])]
    R = collections.defaultdict(list)
    for sid, jp, k in rows:
        if not k:
            if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', jp): R['미번역'].append((sid, jp))
            continue
        flat = k.replace(SP, ' ').replace('\n', ' ')
        if re.search(r'[\u3040-\u30ff\u4e00-\u9fff]', k):
            R['남은일본어'].append((sid, jp, k, ''.join(re.findall(r'[\u3040-\u30ff\u4e00-\u9fff]', k))))
        if sorted(TOK.findall(jp)) != sorted(TOK.findall(k)):
            R['토큰'].append((sid, jp, k))
        if re.search('[%s][ \u3000%s]+\\S' % (re.escape(PUNCT), SP), k):
            R['부호뒤공백'].append((sid, jp, k))
        if k.count('\n') != jp.count('\n'):
            R['줄수'].append((sid, jp, k, '%d→%d' % (jp.count('\n'), k.count('\n'))))
        for m in re.finditer(r'([가-힣]+?)(%s)(?=[\s\u3000,.!?…~！？]|$)' % '|'.join(sorted(list(Z) + list(RO), key=len, reverse=True)), flat):
            n, j = m.group(1), m.group(2)
            if not josa_bad(n, j): continue
            toks = kw.tokenize(n)
            if toks and toks[-1].tag.startswith(('NN', 'NP', 'NR', 'SL', 'XSN')) and toks[-1].start + toks[-1].len == len(n):
                R['조사'].append((sid, k, m.group(0)))
        for seg in re.finditer(r'[가-힣]+', flat):
            w = seg.group(0)
            if len(w) < 4: continue
            toks = kw.tokenize(w)
            for a, b in zip(toks, toks[1:]):
                if ((a.tag.startswith('J') or a.tag in ('EC', 'EF')) and b.tag.startswith(('NN', 'NP', 'VV', 'VA', 'MA', 'MM'))
                        and b.form not in ('하', '되', '시', '거', '것', '수', '줄', '때')):
                    R['띄어쓰기'].append((sid, k, w)); break
    g = collections.defaultdict(set)
    for sid, jp, k in rows:
        if k and len(jp) <= 10: g[TOK.sub('', jp).strip(' \u3000\n')].add(re.sub(r'[\s\u3000\u00a0,.!?…~！？]', '', TOK.sub('', k)))
    for j, ks in sorted(g.items()):
        if len(ks) > 1 and j: R['같은원문'].append(('', j, ' / '.join(sorted(ks))))
    if test:
        for name in ('조사', '띄어쓰기', '토큰', '남은일본어', '부호뒤공백', '미번역'):
            print(name, '심은 것 검출', [r[-1] if name not in ('토큰', '미번역') else r[1] for r in R[name] if r[0].startswith('test')])
        return
    # 고유명사 표: 가타카나 낱말(3자 이상, 5회 이상) → 그 줄들의 한글 낱말 상위
    kat = collections.Counter(w for _, jp, _ in rows for w in re.findall(r'[\u30a0-\u30ff]{3,}', jp))
    names = []
    for w, n in kat.most_common():
        if n < 5: break
        c = collections.Counter(x for _, jp, k in rows if w in jp and k for x in re.findall(r'[가-힣]{2,}', k.replace(SP, ' ')))
        names.append((w, n, ' '.join('%s:%d' % kv for kv in c.most_common(6))))
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.startswith('qa_'): os.remove(os.path.join(OUT, f))
    R['이름표'] = names
    for name, lst in R.items():
        with io.open(os.path.join(OUT, 'qa_%s.tsv' % name), 'w', encoding='utf-8') as f:
            for r in lst: f.write('\t'.join(str(x).replace('\n', '\\n') for x in r) + '\n')
    print('줄', len(rows))
    for name, lst in sorted(R.items(), key=lambda x: -len(x[1])): print('  %-8s %d' % (name, len(lst)))


if __name__ == '__main__': main()
