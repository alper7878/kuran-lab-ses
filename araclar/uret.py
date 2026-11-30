"""Kur'an Lab meali için ayet ayet ses üretir.
Meal metni herkese açık siteden okunur: https://kuran-lab.vercel.app/data/meal/<s>.json
Çıktı: meal/<s>/<a>.mp3 ; meal/<s>/durum.json (ayet -> metin özeti; değişmeyen ayet yeniden üretilmez)
Kullanım: python araclar/uret.py <grup-no>   (araclar/gruplar.json içindeki sure listesi)
Ses: yazgı-tts male-04 (Apache-2.0), kullanıcının seçtiği "A" derinlik ayarıyla.
"""
import json, os, re, sys, subprocess, hashlib, urllib.request
SES = 'male-04'
EFEKT = "aresample=48000,asetrate=48000*0.97,aresample=48000,atempo=1.0309,equalizer=f=110:t=q:w=1:g=2,aecho=0.9:0.5:50|100:0.22|0.12,loudnorm=I=-16"
SITE = 'https://kuran-lab.vercel.app/data/meal/{}.json'
def temiz(t):
    t = re.sub(r'\b(\d{1,3}):(\d{1,3})-(\d{1,3})\b', r'\1. sure \2 ile \3. ayetler', t)
    t = re.sub(r'\b(\d{1,3}):(\d{1,3})\b', r'\1. sure \2. ayet', t)
    t = t.replace('[', ', ').replace(']', ', ')
    t = t.translate(str.maketrans({'â':'a','î':'i','û':'u','Â':'A','Î':'İ','Û':'U','’':'','‘':'',"'":'','“':'','”':'','"':''}))
    t = re.sub(r'\s+', ' ', t)
    t = re.sub(r'\s*[;:]\s*', '. ', t)
    if not re.search(r'[.!?]\s*$', t.strip()): t = t.strip() + '.'
    t = re.sub(r'\s+,', ',', t); t = re.sub(r',\s*([.;:!?,])', r'\1', t); t = re.sub(r',\s*,', ',', t)
    return t.strip()
def ozet(t): return hashlib.sha1((SES + '|A|' + temiz(t)).encode()).hexdigest()[:12]
TTS = None
def tts():
    global TTS
    if TTS is None:
        from yazgi_tts import YazgiTTS, RATE
        TTS = (YazgiTTS(), RATE)
    return TTS
def adlar(sf):
    # sure geçişlerinde okunan sure adları: meal/ad/<s>.mp3
    T = json.load(open('araclar/sure_adlari.json')); d = 'meal/ad'; os.makedirs(d, exist_ok=True)
    dp = f'{d}/durum.json'; durum = json.load(open(dp)) if os.path.exists(dp) else {}
    for s, ad in enumerate(T, 1):
        t = f'{ad} suresi.'; h = ozet(t); out = f'{d}/{s}.mp3'
        if durum.get(str(s)) == h and os.path.exists(out): continue
        m, rate = tts()
        sf.write('/tmp/a.wav', m.say(temiz(t), voice=SES), rate)
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/a.wav', '-af', EFEKT, '-ac', '1', '-ar', '24000', '-b:a', '32k', out], check=True)
        durum[str(s)] = h; print('ad', s, ad, flush=True)
    json.dump(durum, open(dp, 'w'), ensure_ascii=False, sort_keys=True)
def main():
    g = int(sys.argv[1]); sureler = json.load(open('araclar/gruplar.json'))[g]
    import soundfile as sf
    if g == 0: adlar(sf)
    for s in sureler:
        v = json.load(urllib.request.urlopen(SITE.format(s), timeout=60))['v']
        d = f'meal/{s}'; os.makedirs(d, exist_ok=True)
        dp = f'{d}/durum.json'; durum = json.load(open(dp)) if os.path.exists(dp) else {}
        for a, t in enumerate(v, 1):
            if not t: continue
            h = ozet(t); out = f'{d}/{a}.mp3'
            if durum.get(str(a)) == h and os.path.exists(out): continue
            m, rate = tts()
            sf.write('/tmp/a.wav', m.say(temiz(t), voice=SES), rate)
            subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', '/tmp/a.wav', '-af', EFEKT, '-ac', '1', '-ar', '24000', '-b:a', '32k', out], check=True)
            durum[str(a)] = h
            print('ok', s, a, flush=True)
        json.dump(durum, open(dp, 'w'), ensure_ascii=False, sort_keys=True)
if __name__ == '__main__': main()
