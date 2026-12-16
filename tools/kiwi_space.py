# -*- coding: utf-8 -*-
r"""붙은 띄어쓰기 되살리기 (2026-12-16 하스피 «ㄱㄱ» — 오르타 번역 점검) — qa_띄어쓰기.tsv 에 걸린 항목만
  Kiwi space(reset_whitespace=False)로 «공백을 넣기만» 하고, 공백을 뺀 알맹이가 원래와 같을 때만 받는다.
  넣는 공백 = 번역문 띄어쓰기 U+00A0. 제어코드($c0·$w0020)·줄바꿈·줄머리 전각 공백은 그대로.
  C:/claude/utils/kiwi-venv/Scripts/python tools/kiwi_space.py [--apply]"""
import io, json, os, re, shutil, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding='utf-8')
SP = '\u00a0'
TOK = re.compile(r'(\$c\d|\$w\d{4})')


BOUND_A = ('J',)                 # 앞 형태소: 조사
BOUND_A2 = ('EC', 'EF', 'ETM')    # 앞 형태소: 연결·종결·관형형 어미
BOUND_B = ('NNG', 'NNP', 'NP', 'NR', 'VV', 'VA', 'MAG', 'MAJ', 'MM', 'XPN', 'SN')
NOSPLIT_B = {'하', '되', '시', '거', '것', '수', '줄', '때', '지', '만', '등', '중', '번', '년', '개', '기'}


def fix_line(kw, line):
    """조사·어미 바로 뒤에 다음 낱말이 붙은 곳에만 공백(U+00A0)을 넣는다 — 명사끼리는 안 쪼갠다."""
    out = []
    for p in TOK.split(line):
        if TOK.fullmatch(p) or not re.search('[가-힣]{3,}', p):
            out.append(p); continue
        ins = set()
        for m in re.finditer('[가-힣]+', p):
            w = m.group(0)
            if len(w) < 3: continue
            toks = kw.tokenize(w)
            for a, b in zip(toks, toks[1:]):
                if (a.tag.startswith(BOUND_A) or a.tag in BOUND_A2) and b.tag in BOUND_B and b.form not in NOSPLIT_B \
                        and a.start + a.len == b.start and 0 < b.start < len(w):
                    ins.add(m.start() + b.start)
        out.append(''.join((SP if i in ins else '') + c for i, c in enumerate(p)))
    return ''.join(out)


def main():
    from kiwipiepy import Kiwi
    kw = Kiwi()
    for w in '오르타 이바 에미데 스트라테 드래곤메어 아바드 엣지 예리코 시커 다마드 쿠리아 바툰 디디 카마 에브레인 아인 제도 공성생물 그리고리그 중앙의지 생명로 크레이멘 이러니저러니 푸키오 누프 도래민족 제국군 공성유닛 자가수복 항공모함 십수만 십수'.split():
        kw.add_user_word(w, 'NNP', 0)
    ko = json.load(io.open(os.path.join(ROOT, 'trans', 'ko.json'), encoding='utf-8'))
    hit = set()
    for l in io.open(os.path.join(ROOT, 'work', 'review', 'qa_띄어쓰기.tsv'), encoding='utf-8'):
        sid = l.split('\t')[0]
        f, i = sid.rsplit('#', 1); hit.add((f, i))
    n = 0; log = []
    for rel, d in ko.items():
        b = os.path.basename(rel)
        for i, t in d.items():
            if (b, i) not in hit or not t: continue
            new = '\n'.join(fix_line(kw, x) for x in t.split('\n'))
            if new != t:
                n += 1; log.append((b, i, t, new)); d[i] = new
    for b, i, t, new in log[:15]:
        print('%s#%s\n   %s\n → %s' % (b, i, t.replace('\n', '⏎')[:150], new.replace('\n', '⏎')[:150]))
    print('바뀐 항목', n)
    with io.open(os.path.join(ROOT, 'work', 'review', 'kiwi_space_log.tsv'), 'w', encoding='utf-8') as f:
        for b, i, t, new in log: f.write('%s#%s\t%s\t%s\n' % (b, i, t.replace('\n', '\\n'), new.replace('\n', '\\n')))
    if '--apply' in sys.argv:
        p = os.path.join(ROOT, 'trans', 'ko.json'); shutil.copy2(p, p + '.bak_kiwisp')
        io.open(p, 'w', encoding='utf-8').write(json.dumps(ko, ensure_ascii=False, indent=1))
        print('적용 · 백업 ko.json.bak_kiwisp')


if __name__ == '__main__': main()
