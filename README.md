# Kur'an Lab meal sesleri

[Kur'an Lab](https://kuran-lab.vercel.app) mealinin ayet ayet sesli okuması. Uygulama bu dosyaları buradan çalar.

- Adres biçimi: `https://alper7878.github.io/kuran-lab-ses/meal/<sure>/<ayet>.mp3`
- Ses: [yazgı-tts](https://huggingface.co/erkamk/yazgi-tts-1) `male-04` (Apache-2.0), hafif oda tınısı.
- Metin: Kur'an Lab meali (kuran-lab.vercel.app/data/meal). Meal değişince yalnız değişen ayetler yeniden üretilir (`meal/<sure>/durum.json`).
- Üretim: `.github/workflows/uret.yml`. Dış paket yazma yetkisi olmayan işte çalışır; paketin SHA-256 özeti sabitlenmiştir.
