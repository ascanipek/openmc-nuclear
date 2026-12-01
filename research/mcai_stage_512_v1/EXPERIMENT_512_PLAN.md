# Yeni MCAI 512 deneyi — kontrollü araştırma planı

Mevcut `beavrs_derived_3d_assembly_v2_proposed` model, 17×17 demet,
264 yakıt, 24 kılavuz ve bir enstrümantasyon konumu korunur. Eski üretimle
aynı 20×17×17 mesh, OpenMC 0.16.0, ENDF/B-VIII.0 indeks kontrolü,
600 toplam/300 inaktif batch, 80.000 parçacık/nesil, bir nesil/batch ve
altı thread kullanılır. Başlatma, durum, açık devam ve ZIP teslimi mevcut
`v2_student_runner` / `v2_transfer` mekanizmasını kullanır. Yeni uzun
transport hesabı bu hazırlıkta başlatılmadı.

## Örnekleme

Onaylı araştırma aralıkları `configs/v2_parameter_space_pilot_scope_v1.json`
dosyasından aynen okunur; BEAVRS'ın doğrulanmış işletme aralıkları değildir.
Sekiz sıralı girdi `candidate_512.csv` içindedir. Geliştirme için scramble
Sobol seed **20261201**, nihai test için ayrı scramble seed **20261202**
kullanıldı. İki akışta sırasıyla ilk 448 ve ilk 64 geçerli nokta alındı;
indeksler dosyada saklıdır. Önceki 512'nin senaryo kimliği ve sekizli
parametre kombinasyonlarıyla tekrar yoktur. Geometri, IF97 sıvı su bölgesi,
basınç–sıcaklık ve pelet/kaplama boşluğu kontrolleri mevcut
`resolve_proposed` ile yapıldı; reddedilen aday sayısı sıfırdır.

Pelet girdisi **yarıçaptır** (`pellet_radius_cm`), çap değildir. Soğutucu
basıncı OpenMC'nin doğrudan transport değişkeni olarak girmez; V2 çözücüde
IF97 su yoğunluğunu belirler ve böylece moderator atom yoğunluklarını
değiştirir. Sınırlar ve kaynak ayrımı ortak onaylı parametre dosyasındadır.

Her öğrenciye 112 geliştirme ve 16 dondurulmuş test senaryosu verildi.
Nihai test sonuçları, üretim anında eğitim/hiperparametre seçimi/eşik
kalibrasyonuna alınmayacaktır. Kimlik ve bölüm `assignment.json` içinde
merkezî olarak sabitlenmiştir. Planlanan 64 test sonucu ancak önceden
dondurulmuş modelle tek birincil değerlendirmede kullanılacaktır.

## Maliyet ve karar sınırı

Önceki yerel 32'lik gruplar yaklaşık 8,5–9,3 saatti; doğrusal 128'lik
karşılık **yaklaşık 34–37 saat/paket** olur. Bu bir garanti değildir.
Grup tavanı 48 saattir; çalışan koşu bütçe zamanlayıcısıyla kesilebilir,
tamamlananların dosyaları korunur. Mevcut runner `budget_exhausted`
durumunu otomatik sürdüremez: öğrenci bunu danışmana bildirmelidir;
onaylı süre kapsamı gözden geçirilmeden yeni çalıştırma yapılmaz.
Öğrencilerin CPU/RAM/disk ve nükleer veri kurulumları kendi makinelerinde
ayrıca doğrulanmalıdır.

`completed` yalnız yazılımsal tamamlanmadır; fiziksel doğrulama,
kaynak yakınsaması veya ML kabulü değildir.
