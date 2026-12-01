# Stage 512 teknik test sonucu

- Eski veri denetimi: 512/512 benzersiz senaryo, kaynak deneme durumu
  `completed` ve zorunlu dört çıktı dosyası mevcut; 464/25/23 bölme
  kimlikleri çakışmıyor. Fiziksel kabul sonucu çıkarılmadı.
- Yeni katalog: 512/512 benzersiz senaryo, eski 512 ile sıfır kimlik ve
  sıfır sekizli fiziksel kombinasyon tekrarı. 448 geliştirme + 64 nihai
  test; her öğrenciye 112 + 16. Sobol üretiminde 0 geçersiz aday.
- Dört paket: `verify_package(require_approval=True)` ve mevcut
  `preflight` her birinde 128/128 geçti; durum `not_started`,
  `transport_started=false`.
- Dört taşınabilir ZIP: temiz geçici `student/` dizinine açıldı;
  içindeki kodla paket `verify` ve 128/128 `preflight` geçti.
  SHA-256 ve boyutlar `archive_report.json` içindedir.
- Mevcut `tests/` kümesi: **97 test + 18 alt test geçti**. Tam depo
  toplayıcısı ayrı PyTorch araştırma testlerinde hesap ortamında
  `torch` bulunmadığı için durdu; ana V2 test kümesi ayrıca çalıştırıldı.
  `pytest` yalnız `/tmp` altında sağlandı, Conda ortamı değiştirilmedi.
- Yeni `resume_checked.py`: iki mock testi geçti; eksik tamamlanmış
  çıktı açık `resume` çağrısını engelliyor. Gerçek launch/resume yapılmadı.
- Merkezî `collect.py`, mevcut doğrulanan V2 import aracına ve yeni
  `assignment.json` pinine bağlandı. Gerçek yeni sonuç teslimi henüz
  olmadığı için yeni ZIP teslimlerinin uçtan uca importu **henüz
  sınanmadı**; mevcut import testleri V2 test kümesinde geçti.

Bu sonuçlar yalnız teknik hazırlıktır; istatistiksel yakınsama,
fiziksel doğrulama veya eğitim veri kabulü değildir.
