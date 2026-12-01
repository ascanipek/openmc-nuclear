# Dondurulmuş nihai test ve sonuç toplama protokolü

1. `candidate_512.csv`, `catalogue.json` ve `assignment.json` SHA-256
   kimlikleri dağıtım öncesi saklanır. 64 `final_test` kimliği sonuç
   görülmeden sabittir. Bu kimlikler model eğitimine, CV'ye, Optuna'ya,
   ensemble ağırlığına ve belirsizlik/eşik kalibrasyonuna alınmaz.
2. Geliştirme havuzu yalnız 448 yeni koşu adayıdır. Bunların bilimsel
   kabulü ayrıca yapılır; başarılı transport kaydı otomatik veri kabulü
   değildir.
3. Öğrenci `student/` ZIP'ini kendi klasörüne açar; OpenMC 0.16.0 ve
   `OPENMC_CROSS_SECTIONS` veri kütüphanesini kurar. `preflight` geometri,
   sıcaklık ve nükleer veri kapsamını test eder; CPU, disk ve gerçek zaman
   maliyeti ayrıca kontrol edilmelidir.
4. Her pakette `launch` bir kez kullanılır. `status` ve `stop` mevcut
   komutlardır. Makine kapanması/başarısızlık sonrasında yalnız
   `resume_checked.py`, kaydedilmiş tamamlanan her koşunun çıktı yapısını
   ve manifest ile fiziksel girdi/hesap eşleşmesini doğrulayarak mevcut
   `resume` işlevini çağırır. `budget_exhausted` için yeni teknik süre
   kararı gerekir. Tamamlanmış koşu yeniden çalıştırılmaz.
5. Teslim, `scripts/v2_transfer.py export` ile yapılır. Merkezde
   `python research/mcai_stage_512_v1/collect.py <ZIP>` mevcut
   `v2_transfer.import_zip` doğrulayıcısını yeni `assignment.json` piniyle
   kullanır. ZIP checksum, paket/manifest hash, senaryo kimliği, giriş,
   hesap ve alan şeması uyuşmazlığı reddedilir. Gerçek yeni teslim henüz
   bulunmadığından tam uçtan uca import ancak sonuçlar geldikten sonra
   doğrulanabilir.
6. Nihai model ve değerlendirme protokolü test sonuçları gelmeden
   dondurulmalıdır. Kaydedilecek metrikler k MAE/RMSE/en büyük hata,
   k=1 eşik uyuşmazlığı, 3B yakıt maskesinde göreli L2, eksenel profil
   hatası, negatif alan payı ve MC belirsizlikleridir. Sayısal eşikler
   fiziksel kabul olarak otomatik uygulanmaz.

Bu 64 senaryo mevcut veri içinden seçilmedi; farklı scramble Sobol
akışından yeni ve ayrık koşullardır. Yine de parametre uzayı ve model
tasarımı eski veriler incelenerek belirlendiği için yalnız kullanım
izolasyonu sağlanmıştır; fiziksel bağımsızlık iddiası yoktur.
