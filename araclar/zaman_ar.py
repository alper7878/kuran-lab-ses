"""Hafız (Mişârî el-Afâsî) ayet seslerinin kelime zamanları: quran.com API (recitation 7) 'segments'.
Çıktı: zaman/ar/alafasy/<s>.json  {"<ayet>": {"u": "<ses yolu>", "t": [[kelime_no, başlangıç_ms, bitiş_ms]...]}}
Ek: zaman/_ham/ (inceleme için ham örnekler), zaman/_rapor.txt (ses dosyası süre karşılaştırması).
Dış paket yok; yalnız urllib + ffprobe.
"""
import json, os, sys, subprocess, urllib.request, time
UA = {'User-Agent': 'kuran-lab-zaman/1.0 (github.com/alper7878/kuran-lab-ses)'}
def get(u, tries=4):
    for k in range(tries):
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))
        except Exception as e:
            err = e; time.sleep(2 + 3 * k)
    raise err
def sure_al(s):
    files = []; page = 1
    while True:
        d = get(f'https://api.quran.com/api/v4/recitations/7/by_chapter/{s}?per_page=50&page={page}&fields=segments')
        files += d.get('audio_files', [])
        nx = (d.get('pagination') or {}).get('next_page')
        if not nx: break
        page = nx
    return files
def segs(f):
    out = []
    for sg in f.get('segments') or []:
        if not isinstance(sg, list) or len(sg) < 3: continue
        try: pos, a, b = int(sg[-3]), int(sg[-2]), int(sg[-1])
        except Exception: continue
        out.append([pos, a, b])
    return out
def sure_len(u):
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', u], capture_output=True, text=True, timeout=90)
        return round(float(r.stdout.strip()), 3)
    except Exception as e: return f'hata {e}'
def main():
    os.makedirs('zaman/ar/alafasy', exist_ok=True); os.makedirs('zaman/_ham', exist_ok=True)
    rap = []
    for u, ad in [('https://api.quran.com/api/v4/resources/recitations?language=en', 'recitations.json'),
                  ('https://api.qurancdn.com/api/qdc/audio/reciters?locale=en', 'qdc_reciters.json')]:
        try: json.dump(get(u), open('zaman/_ham/' + ad, 'w'), ensure_ascii=False, indent=1)
        except Exception as e: rap.append(f'{ad}: {e}')
    sl = [int(x) for x in sys.argv[1:]] or list(range(1, 115))
    say = 0; bos = 0
    for s in sl:
        try: F = sure_al(s)
        except Exception as e: rap.append(f'sure {s}: {e}'); continue
        if s in (1, 2): json.dump(F[:8], open(f'zaman/_ham/v4_{s}.json', 'w'), ensure_ascii=False, indent=1)
        R = {}
        for f in F:
            vk = f.get('verse_key', ''); a = vk.split(':')[-1]
            t = segs(f)
            if t: R[a] = {'u': f.get('url', ''), 't': t}; say += 1
            else: bos += 1
        json.dump(R, open(f'zaman/ar/alafasy/{s}.json', 'w'), ensure_ascii=False, separators=(',', ':'))
        print('ar', s, len(R), flush=True)
    rap.append(f'zamanlı ayet: {say}, zamansız: {bos}')
    # aynı kayıt mı? süre karşılaştırması
    for s, a, g in [(1, 1, 1), (2, 255, 262), (36, 1, 3706), (112, 1, 6222)]:
        try: u = get(f'https://api.quran.com/api/v4/recitations/7/by_ayah/{s}:{a}')['audio_files'][0]['url']
        except Exception as e: u = f'hata {e}'
        qc = u if u.startswith('http') else 'https://verses.quran.com/' + u
        isl = f'https://cdn.islamic.network/quran/audio/128/ar.alafasy/{g}.mp3'
        rap.append(f'{s}:{a}  quran.com={sure_len(qc)} ({qc})  islamic.network={sure_len(isl)}')
    open('zaman/_rapor.txt', 'w').write('\n'.join(rap) + '\n')
    print('\n'.join(rap))
if __name__ == '__main__': main()
