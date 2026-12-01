# v2_ogrenci_02_beavrs_v2_pilot_scope_v1

Atanmis senaryo: 128. 01_calistir.ipynb Run All onaydan sonra bagimsiz WSL iscisini baslatir. 02_sonuclari_incele.ipynb salt okur. Taslak paket uretim icin kapalidir.

Bu paket yeni MCAI stage_512 araştırma grubudur; 128 koşu, 48 saatlik grup tavanı. `completed` fiziksel kabul değildir.
Proje kökünde `openmc-proje` WSL Conda ortamında:

- Ön kontrol: `python scripts/v2_student_production.py preflight student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1`
- Başlat: `python scripts/v2_student_production.py launch student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1`
- Durum: `python scripts/v2_student_production.py status student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1`
- Durdur: `python scripts/v2_student_production.py stop student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1`
- Kesintiden sonra açık devam: `python research/mcai_stage_512_v1/resume_checked.py student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1`
- Teslim: `python scripts/v2_transfer.py export student_packages/mcai_stage_512_v1/v2_ogrenci_02_beavrs_v2_pilot_scope_v1 deliveries/v2_ogrenci_02_beavrs_v2_pilot_scope_v1.zip`
Nükleer veri yolu `OPENMC_CROSS_SECTIONS` ile ayarlanır. İlk çalıştırmadan önce OpenMC 0.16.0, ENDF/B-VIII.0 ve boş disk alanını kontrol edin. Başlat komutu başarısız/durmuş grubu otomatik sürdürmez. `budget_exhausted` mevcut runner ile sürdürülemez; danışmana bildirin.
