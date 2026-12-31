"""data.js(지점마다의 해마다 값)와 data/summary.json(페이지에 적는 수)을 만든다. 내장 기능만 쓴다.

    python build.py
work/old.json(물환경정보시스템 연평균 1997~2016), work/recent.json(수질측정망 월 자료의 연평균 2016~2025), work/list.json(지점 이름과 시도), work/rivers.json(시군구)이 있어야 한다.
"""
import collections, json, math, re, statistics as st
from pathlib import Path

H = Path(__file__).parent; W = H / 'work'
Y0, Y1 = 1997, 2025
ITEMS = ('bod', 'tp', 'tn')
MONTHS = 9
STEP = 1.25   # 이보다 크게 달라진 것만 달라졌다고 센다


def load():
    v = collections.defaultdict(dict)
    for key, d in json.loads((W / 'recent.json').read_text()).items():
        s, y = key.split('|')
        for k in ITEMS:
            if k in d and d[k][1] >= MONTHS and d[k][0] > 0:
                v[s, k][int(y)] = d[k][0]
    for r in json.loads((W / 'old.json').read_text('utf-8')):
        for k in ITEMS:
            x = r.get('IEM_' + k.upper())
            if x not in (None, '') and float(x) > 0:
                v[r['WQMN_CODE'], k][int(r['YEAR'])] = float(x)
    del v['2002A10', 'tn'][2012]   # 반변천1의 94.697. 앞뒤 해는 1.4쯤이라 잘못 적힌 값으로 보고 뺀다
    return v


def places():
    """{지점: (이름, 시군구 또는 시도)}"""
    L = json.loads((W / 'list.json').read_text('utf-8'))['list_2']
    top = {r['CODE']: r['WQMN_NM'] for r in L if r['LV'] == 1}
    by = collections.defaultdict(list)
    for reg, sites in json.loads((W / 'rivers.json').read_text('utf-8'))['sites'].items():
        for s in sites:
            by[s[0]].append(reg)
    short = {'전남광주통합특별시': '전남광주', '강원특별자치도': '강원', '전북특별자치도': '전북', '제주특별자치도': '제주', '세종특별자치시': '세종', '충청북도': '충북', '충청남도': '충남', '경상북도': '경북', '경상남도': '경남', '경기도': '경기'}
    out = {}
    for r in L:
        if r['LV'] == 2:
            sido = top[r['UPPER_CODE']]; sd = short.get(sido, sido[:2]); n = r['WQMN_NM']
            c = [x for x in by[n] if x.split()[0] in ({'전남', '광주'} if sd == '전남광주' else {sd})]
            q = c[0].split(' ', 1) if len(c) == 1 else [sd]
            out[r['CODE']] = n, q[0], q[1] if len(q) > 1 else ''
    return out


def panel(v, k):
    """1997~2025년을 거의 다 잰 지점: 26해 이상, 처음 3년과 마지막 3년이 모두 있음"""
    need = [Y0, Y0 + 1, Y0 + 2, Y1 - 2, Y1 - 1, Y1]
    return sorted(s for (s, i), d in v.items() if i == k and len([y for y in d if Y0 <= y <= Y1]) >= 26 and all(y in d for y in need))


def ends(d):
    return st.mean(d[y] for y in range(Y0, Y0 + 3)), st.mean(d[y] for y in range(Y1 - 2, Y1 + 1))


if __name__ == '__main__':
    v, P = load(), places(); S = {}
    for k in ITEMS:
        p = panel(v, k); e = {s: ends(v[s, k]) for s in p}
        worst = sorted(p, key=lambda s: -e[s][0])[:len(p) // 4]
        med = lambda ss: [round(st.median(v[s, k][y] for s in ss if y in v[s, k]), 4) for y in range(Y0, Y1 + 1)]
        S[k] = {'n': len(p), 'med': med(p), 'worst': med(worst), 'down': sum(b * STEP < a for a, b in e.values()), 'up': sum(a * STEP < b for a, b in e.values()),
                'up_sites': [[*P.get(s, (s, '', '')), *[round(x, 3) for x in e[s]]] for s in sorted(p, key=lambda s: e[s][0] / e[s][1]) if e[s][0] * STEP < e[s][1]],
                'steps': [round(100 * (math.exp(st.median(math.log(v[s, k][y] / v[s, k][y - 1]) for s in p if y in v[s, k] and y - 1 in v[s, k])) - 1), 1) for y in range(Y0 + 1, Y1 + 1)]}
        if k == 'bod':
            S['bod']['over3'] = [[sum(round(v[s, k][y], 1) > c for s in p if y in v[s, k]) for y in range(Y0, Y1 + 1)] for c in (3, 5, 10)]
    rows = []
    for s, (n, sd, sg) in sorted(P.items(), key=lambda x: (x[1][1], x[1][2] or '힣', x[1][0])):
        a = [[round(v[s, k][y], 1 if k == 'bod' else 3 if k == 'tp' else 2) if y in v[s, k] else 0 for y in range(Y0, Y1 + 1)] for k in ITEMS]
        if sum(x > 0 for x in a[0]) >= 5:
            rows.append([s, n, sd, sg, *a])
    S['shown'] = len(rows); S['noplace'] = sum(not r[3] for r in rows)
    (H / 'data').mkdir(exist_ok=True)
    (H / 'data/summary.json').write_text(json.dumps(S, ensure_ascii=False, indent=1), 'utf-8')
    (H / 'data.js').write_text('const D=' + json.dumps(rows, ensure_ascii=False, separators=(',', ':')).replace('],["', '],\n["') + ';\n', 'utf-8', newline='\n')
    h = H / 'index.html'
    h.write_text(re.sub(r'const OVER5=.*?;', 'const OVER5=' + json.dumps(S['bod']['over3'][1], separators=(',', ':')) + ';', h.read_text('utf-8'), count=1), 'utf-8', newline='\n')
