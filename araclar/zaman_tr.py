"""Türkçe meal seslerinin kelime zamanlarını çıkarır (dış paket yok: yalnız ffmpeg + Python).
Yöntem: ffmpeg silencedetect ile konuşma/sessizlik aralıkları bulunur; konuşulan metin (uret.temiz)
kelimelere ayrılır, kelime ağırlıkları (ünlü ve ünsüz sayısı) konuşma süresine yayılır; noktalama
sonlarındaki sınırlar en yakın sessizliğe oturtulur (dinamik programlama).
Çıktı: zaman/tr/<s>.json  {"<ayet>": {"w": [kelime...], "t": [[başlangıç_ms, bitiş_ms]...]}}
Kullanım: python araclar/zaman_tr.py [sure ...]   (metin: data/meal klasörü ya da site)
"""
import json, os, re, sys, subprocess, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from uret import temiz, SITE
SESLI = set('aeıioöuüAEIİOÖUÜ')
WRE = re.compile(r"[0-9A-Za-zÇĞİÖŞÜçğıöşü]+")
def norm(w):
    return w.replace('İ', 'i').replace('I', 'ı').lower()
def agirlik(w):
    v = sum(1 for c in w if c in SESLI); n = len(w) - v
    return 0.35 + v * 1.0 + n * 0.55
def sessizlik(mp3):
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp3, '-af', 'silencedetect=noise=-34dB:d=0.13', '-f', 'null', '-'],
                       capture_output=True, text=True).stderr
    dur = re.search(r'Duration: (\d+):(\d+):([\d.]+)', r)
    D = int(dur[1]) * 3600 + int(dur[2]) * 60 + float(dur[3])
    sil = []; st = None
    for line in r.splitlines():
        m = re.search(r'silence_start: ([\d.]+)', line)
        if m: st = float(m[1])
        m = re.search(r'silence_end: ([\d.]+)', line)
        if m and st is not None: sil.append((max(0, st), float(m[1]))); st = None
    if st is not None: sil.append((st, D))
    return D, sil
def hizala(text, D, sil):
    # konuşma aralıkları
    seg = []; t = 0.0
    for a, b in sil:
        if a > t + 0.02: seg.append((t, a))
        t = max(t, b)
    if D > t + 0.02: seg.append((t, D))
    if len(seg) > 1 and seg[-1][1] - seg[-1][0] < 0.18: seg.pop()
    if not seg: seg = [(0, D)]
    T = sum(b - a for a, b in seg)
    # sıkıştırılmış zaman -> gerçek zaman
    def gercek(x):
        acc = 0.0
        for a, b in seg:
            L = b - a
            if x <= acc + L + 1e-9: return a + (x - acc)
            acc += L
        return seg[-1][1]
    C = []; acc = 0.0  # iç sessizlik noktaları (sıkıştırılmış)
    for a, b in seg[:-1]:
        acc += b - a; C.append(acc)
    # kelimeler ve öbek sınırları
    toks = []; bnd = []
    for m in re.finditer(r"[0-9A-Za-zÇĞİÖŞÜçğıöşü]+|[,.!?;:]", text):
        x = m.group(0)
        if x[0] in ',.!?;:':
            if toks and (not bnd or bnd[-1] != len(toks)): bnd.append(len(toks))
        else: toks.append(x)
    if not toks: return [], []
    W = [agirlik(w) for w in toks]; Wt = sum(W)
    cum = [0.0]
    for x in W: cum.append(cum[-1] + x)
    B = list(range(1, len(toks)))           # tüm kelime sınırları
    pun = set(bnd)
    tau = [cum[k] / Wt * T for k in B]
    n, m = len(B), len(C); INF = 1e18
    skC = 0.55
    dp = [[INF] * (m + 1) for _ in range(n + 1)]; bk = [[None] * (m + 1) for _ in range(n + 1)]
    dp[0][0] = 0
    for i in range(n + 1):
        for j in range(m + 1):
            v = dp[i][j]
            if v >= INF: continue
            if i < n:
                sk = 0.45 if B[i] in pun else 0.04
                if v + sk < dp[i + 1][j]: dp[i + 1][j] = v + sk; bk[i + 1][j] = (i, j, 0)
            if j < m and v + skC < dp[i][j + 1]: dp[i][j + 1] = v + skC; bk[i][j + 1] = (i, j, 0)
            if i < n and j < m:
                d = abs(tau[i] - C[j]) - (0.15 if B[i] in pun else 0)
                if abs(tau[i] - C[j]) < max(1.6, 0.25 * T) and v + d < dp[i + 1][j + 1]: dp[i + 1][j + 1] = v + d; bk[i + 1][j + 1] = (i, j, 1)
    anc = [(0.0, 0.0), (Wt, T)]
    i, j = n, m
    while (i, j) != (0, 0):
        pi, pj, mt = bk[i][j]
        if mt: anc.append((cum[B[pi]], C[pj]))
        i, j = pi, pj
    anc = sorted(set(anc))
    def harita(w):
        for (w0, t0), (w1, t1) in zip(anc, anc[1:]):
            if w <= w1 + 1e-9: return t0 + (t1 - t0) * ((w - w0) / (w1 - w0) if w1 > w0 else 0)
        return T
    out = []
    for k in range(len(toks)):
        s = gercek(harita(cum[k]) + 1e-4); e = gercek(harita(cum[k + 1]) - 1e-4)
        out.append([int(s * 1000), int(max(e, s) * 1000)])
    return toks, out
def metin(s):
    p = f'../kuran-lab/data/meal/{s}.json'
    if os.path.exists(p): return json.load(open(p))['v']
    return json.load(urllib.request.urlopen(SITE.format(s), timeout=60))['v']
def main():
    sl = [int(x) for x in sys.argv[1:]] or list(range(1, 115))
    os.makedirs('zaman/tr', exist_ok=True)
    for s in sl:
        v = metin(s); R = {}
        dp = f'meal/{s}/durum.json'; durum = json.load(open(dp)) if os.path.exists(dp) else {}
        from uret import ozet
        for a, t in enumerate(v, 1):
            f = f'meal/{s}/{a}.mp3'
            if not t or not os.path.exists(f) or durum.get(str(a)) != ozet(t): continue
            D, sil = sessizlik(f)
            w, tm = hizala(temiz(t), D, sil)
            R[str(a)] = {'w': [norm(x) for x in w], 't': tm}
        json.dump(R, open(f'zaman/tr/{s}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        print('tr', s, len(R), flush=True)
if __name__ == '__main__': main()
