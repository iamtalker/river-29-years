"""data.js를 build.py와 따로 다시 세어, 페이지와 README에 적은 수와 견준다."""
import json, re, statistics as st, unittest
from pathlib import Path

H = Path(__file__).parent.parent
D = json.loads((H / 'data.js').read_text('utf-8')[len('const D='):].rstrip().rstrip(';'))
S = json.loads((H / 'data/summary.json').read_text('utf-8'))
PAGE, READ = (H / 'index.html').read_text('utf-8'), (H / 'README.md').read_text('utf-8')


def panel(j):
    return [r[4 + j] for r in D if sum(x > 0 for x in r[4 + j]) >= 26 and all(r[4 + j][i] for i in (0, 1, 2, 26, 27, 28))]


class T(unittest.TestCase):
    def test_shape(self):
        self.assertEqual(len(D), S['shown']); self.assertEqual(len({r[0] for r in D}), len(D))
        for r in D:
            self.assertEqual([len(x) for x in r[4:]], [29] * 3); self.assertTrue(r[1] and r[2])
        for t in (PAGE, READ):
            self.assertIn(f'하천 {len(D)}곳', t)

    def test_nakdong(self):
        up = [x[0] for x in S['bod']['up_sites']]
        for n in ('상주2', '상주3', '산곡', '강정'): self.assertIn(n, up); self.assertIn(n, PAGE)
        for r in D:
            if r[1] in ('상주2', '상주3', '산곡') and r[2] == '경북': self.assertGreater(min(r[4][16:19]), 1.4 * st.mean(r[4][8:13]))  # 2013~2015년이 2005~2009년보다 모두 높다

    def test_bod(self):
        p = panel(0); over = lambda c: [sum(r[i] > c for r in p) for i in range(29)]
        self.assertEqual(len(p), 495); self.assertEqual(over(5), json.loads(re.search(r'const OVER5=(\[.*?\]);', PAGE)[1]))
        o = over(5); self.assertIn(f'1997년 {o[0]}곳에서 2025년 {o[-1]}곳', PAGE); self.assertIn(f'({o[1]}, {o[2]}, {o[3]}곳)', PAGE)
        self.assertIn(f'1997년 {o[0]}곳, 1998년 {o[1]}곳에서 2025년 {o[-1]}곳', READ); self.assertGreater(1 - o[-1] / st.mean(o[1:4]), .9)
        self.assertIn(f'1998년 {over(10)[1]}곳에서 2025년 {over(10)[-1]}곳', PAGE)
        self.assertIn(f'{S["bod"]["down"]}곳은 BOD가 뚜렷이 줄었고, {S["bod"]["up"]}곳은 뚜렷이 늘었습니다. 나머지 {495 - S["bod"]["down"] - S["bod"]["up"]}곳', PAGE)

    def test_tp(self):
        p = panel(1); m = [round(st.median(r[i] for r in p if r[i]), 3) for i in range(29)]
        self.assertIn(f'1997년 {m[0]}에서 2015년 {m[18]:.3f}로', PAGE); self.assertEqual((min(m[19:]), max(m[19:])), (.039, .044)); self.assertEqual(m[-1], .041)
        w = S['tp']['worst']; self.assertEqual(round(w[18], 3), .107); self.assertTrue(.076 < w[23] < .08); self.assertEqual((round(min(w[24:]), 3), round(max(w[24:]), 3)), (.083, .089))

    def test_official(self):
        """지표누리 '수질현황'(2026-10-19 갱신)의 글: 물금 2005년 2.6, 2025년 1.7. 팔당 2018년부터 1.0~1.4. 대청호 2018년부터 1.0 이하"""
        b = {r[1]: r[4] for r in D if r[0] in ('2022A10', '1017A10', '3008A40')}
        self.assertEqual((b['물금'][8], b['물금'][28]), (2.6, 1.7)); self.assertEqual((min(b['팔당댐'][21:]), max(b['팔당댐'][21:])), (1.0, 1.4)); self.assertLessEqual(max(b['대청댐'][21:]), 1.0)


if __name__ == '__main__':
    unittest.main()
