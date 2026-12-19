// Panduan menyusun dan mengubah portofolio mengikuti kondisi makro.
// Kerangka berpikir umum untuk pasar Indonesia, bukan rekomendasi. Arah dampak per sektor adalah kecenderungan historis;
// setiap emiten tetap harus dicek (utang valas, porsi ekspor, kekuatan harga) sebelum mengambil keputusan.
// `kode` sektor = kode PanduanSektor (lib/panduanSektor.ts); `indikator` = kode IndikatorMakro (stock_app/management/makro_seed.py).

export interface SektorDampak { kode: string; alasan: string }

export interface AlokasiArah {
  aset: string
  arah: 'naik' | 'tetap' | 'turun'
  catatan: string
}

export interface SkenarioMakro {
  id: string
  nama: string
  ringkas: string
  tanda: string[]
  indikator: string[]
  diuntungkan: SektorDampak[]
  dirugikan: SektorDampak[]
  alokasi: AlokasiArah[]
  langkah: string[]
  jebakan: string[]
}

/** Indikator yang paling sering dipakai untuk membaca kondisi makro Indonesia (ditampilkan dari data app). */
export const INDIKATOR_KUNCI = [
  'BI_RATE', 'ID_CPI_YOY', 'ID_INFLASI_INTI', 'ID_PMI', 'ID_KEPERCAYAAN_KONSUMEN', 'ID_PENJUALAN_RITEL',
  'USDIDR', 'DXY', 'ID_CADEV', 'ID_NERACA_DAGANG', 'SBN10Y', 'UST10Y', 'FED_FUNDS',
  'BATUBARA_NEWC', 'CPO', 'NIKEL', 'BRENT', 'EMAS', 'VIX', 'IHSG',
]

export const PRINSIP_PORTOFOLIO: string[] = [
  'Mulai dari tujuan dan jangka waktu, bukan dari kondisi makro. Makro hanya menggeser bobot; tujuan menentukan kerangkanya.',
  'Pakai pola inti–satelit: 60–80% portofolio saham di emiten berkualitas yang layak disimpan di hampir semua kondisi (inti), sisanya diputar mengikuti siklus (satelit). Yang diubah karena makro terutama bagian satelit.',
  'Harga saham bergerak lebih dulu daripada data makro, biasanya 6–9 bulan. Saat data resmi sudah jelas buruk, harga sering sudah turun; saat data sudah jelas bagus, harga sering sudah naik.',
  'Ubah bertahap (mis. 3 tahap dalam 1–3 bulan), bukan sekaligus. Kondisi makro jarang berubah dalam satu rilis data.',
  'Tetapkan batas sebelum ada emosi: maksimal bobot per saham (mis. 10–15%), per sektor (mis. 25–30%), dan dana darurat di luar portofolio.',
  'Satu tema makro jangan dipakai berkali-kali tanpa sadar: bank, properti, dan otomotif sama-sama bertaruh pada suku bunga turun.',
  'Tulis alasan setiap perubahan bobot (indikator apa, nilai berapa, dan apa yang membuat Anda keluar). Tinjau ulang tiap kuartal.',
]

export const LANGKAH_SUSUN: { judul: string; isi: string }[] = [
  { judul: '1. Tetapkan tujuan, jangka waktu, dan toleransi rugi', isi: 'Contoh: dana pensiun 15 tahun, siap melihat portofolio turun 30% tanpa menjual. Jangka waktu < 3 tahun sebaiknya porsi saham kecil.' },
  { judul: '2. Tentukan alokasi aset dasar (strategis)', isi: 'Pembagian kas/deposito, obligasi/SBN, saham, emas, valas yang Anda pegang di kondisi normal. Ini titik tengah; perubahan karena makro hanya menggeser ±5–15 poin persen dari sini.' },
  { judul: '3. Baca kondisi makro saat ini', isi: 'Gunakan tabel indikator di bawah dan halaman Makro & Sektor: arah suku bunga, inflasi, pertumbuhan (PMI, keyakinan konsumen), rupiah, komoditas. Cocokkan dengan skenario yang paling mendekati; boleh lebih dari satu.' },
  { judul: '4. Pilih sektor yang diberi bobot lebih/kurang', isi: 'Ambil sektor yang diuntungkan di skenario itu, lalu cek di Panduan Sektor masing-masing apa metrik yang harus membaik. Jangan membeli sektor hanya karena cocok dengan cerita makro.' },
  { judul: '5. Pilih emiten di dalam sektor', isi: 'Pakai Screener dan halaman emiten: kualitas laba, utang (terutama utang valas saat rupiah melemah), valuasi dibanding sejarahnya. Emiten terbaik di sektor yang kurang disukai sering lebih aman daripada emiten lemah di sektor favorit.' },
  { judul: '6. Atur ukuran posisi', isi: 'Bagian inti dengan bobot lebih besar, satelit lebih kecil. Saham siklikal yang volatil diberi bobot lebih kecil dari saham defensif untuk risiko yang setara.' },
  { judul: '7. Catat rencana di Watchlist', isi: 'Isi harga masuk, target, batas rugi, dan alasan makro di rencana watchlist, supaya keputusan berikutnya bisa dibandingkan dengan rencana awal.' },
  { judul: '8. Tinjau dan seimbangkan ulang', isi: 'Tinjau tiap kuartal atau ketika ada perubahan besar (BI rate berubah, rupiah bergerak > 5% dalam sebulan, komoditas utama bergerak > 20%). Seimbangkan ulang bila bobot menyimpang > 5 poin dari target.' },
]

export const PEMICU_UBAH: string[] = [
  'BI rate berubah arah (pertama kali naik setelah turun, atau sebaliknya).',
  'Inflasi keluar dari sasaran BI selama beberapa bulan berturut-turut.',
  'PMI manufaktur berpindah sisi 50 dan bertahan 2–3 bulan.',
  'Rupiah melemah/menguat tajam dalam waktu singkat, disertai cadangan devisa yang turun/naik.',
  'Harga komoditas utama (batubara, CPO, nikel, minyak) berubah tren, bukan hanya bergejolak sepekan.',
  'Yield UST 10Y atau DXY melonjak (biasanya diikuti arus dana asing keluar dari pasar berkembang).',
  'Tesis emiten berubah: laba tidak sesuai, utang naik, aksi korporasi merugikan pemegang saham minoritas.',
]

export const SKENARIO: SkenarioMakro[] = [
  {
    id: 'PEMULIHAN', nama: 'Pemulihan / awal ekspansi',
    ringkas: 'Ekonomi mulai bangkit setelah melambat: suku bunga sudah turun atau mulai turun, permintaan membaik, laba emiten mulai naik dari dasar. Biasanya fase terbaik untuk saham siklikal dan sensitif suku bunga.',
    tanda: ['PMI naik dari bawah 50 menuju/melewati 50.', 'BI rate turun atau ditahan setelah siklus penurunan.', 'Keyakinan konsumen dan penjualan ritel mulai naik.', 'Inflasi rendah dan terkendali.', 'Pertumbuhan kredit perbankan mulai naik.'],
    indikator: ['ID_PMI', 'BI_RATE', 'ID_KEPERCAYAAN_KONSUMEN', 'ID_PENJUALAN_RITEL', 'ID_CPI_YOY'],
    diuntungkan: [
      { kode: 'PERBANKAN', alasan: 'Pertumbuhan kredit naik dan biaya kredit turun saat debitur pulih.' },
      { kode: 'PROPERTI', alasan: 'Bunga KPR turun dan daya beli pulih; saham properti sering bergerak paling awal.' },
      { kode: 'PEMBIAYAAN', alasan: 'Penjualan kendaraan naik dan biaya dana turun.' },
      { kode: 'SEKURITAS', alasan: 'Volume transaksi dan IPO meningkat saat pasar membaik.' },
      { kode: 'MANUFAKTUR', alasan: 'Utilisasi pabrik naik, leverage operasi mengangkat margin.' },
      { kode: 'RETAIL', alasan: 'Konsumsi diskresioner (otomotif, ritel non-pokok) ikut pulih.' },
    ],
    dirugikan: [
      { kode: 'KESEHATAN', alasan: 'Tetap tumbuh, tetapi kalah menarik dibanding saham siklikal; valuasi premium bisa menyempit.' },
      { kode: 'ENERGI_INFRA', alasan: 'Utilitas dan pembayar dividen stabil relatif tertinggal saat pasar mengejar pertumbuhan.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'naik', catatan: 'Naikkan menuju batas atas alokasi strategis; geser satelit ke siklikal domestik.' },
      { aset: 'Obligasi / SBN', arah: 'tetap', catatan: 'Tenor panjang sudah menikmati penurunan bunga; pertimbangkan ambil sebagian keuntungan.' },
      { aset: 'Kas / deposito', arah: 'turun', catatan: 'Bunga deposito ikut turun; cukup untuk dana darurat dan cadangan beli.' },
      { aset: 'Emas', arah: 'turun', catatan: 'Fungsi lindung nilai kurang dibutuhkan.' },
    ],
    langkah: ['Tambah bobot bertahap pada bank dengan CASA tinggi dan modal kuat, lalu properti/otomotif dengan neraca sehat.', 'Prioritaskan emiten yang labanya paling tertekan saat perlambatan tetapi neracanya selamat (potensi pemulihan laba terbesar).', 'Kurangi saham defensif yang valuasinya sudah tinggi.'],
    jebakan: ['Membeli emiten yang hampir bangkrut hanya karena "siklus sudah berbalik".', 'Menunggu data PMI/PDB benar-benar bagus; harga biasanya sudah naik jauh.', 'Lupa bahwa properti dan bank sama-sama taruhan suku bunga turun (risiko terkonsentrasi).'],
  },
  {
    id: 'EKSPANSI', nama: 'Ekspansi matang / mulai memanas',
    ringkas: 'Ekonomi tumbuh kuat cukup lama, kapasitas mulai penuh, inflasi mulai naik dan bank sentral mulai berbicara tentang pengetatan. Laba masih naik, tetapi kenaikannya melambat dan valuasi sudah tinggi.',
    tanda: ['PMI tinggi tetapi mulai mendatar.', 'Inflasi inti naik mendekati batas atas sasaran BI.', 'BI mulai menahan atau mengisyaratkan kenaikan suku bunga.', 'Harga komoditas naik karena permintaan.', 'Valuasi pasar (PER IHSG) di atas rata-rata historis.'],
    indikator: ['ID_PMI', 'ID_INFLASI_INTI', 'BI_RATE', 'BRENT', 'IHSG'],
    diuntungkan: [
      { kode: 'PERTAMBANGAN', alasan: 'Permintaan dan harga komoditas cenderung kuat di akhir ekspansi.' },
      { kode: 'PERKEBUNAN', alasan: 'Harga CPO dan produk pertanian ikut naik bersama inflasi.' },
      { kode: 'PERBANKAN', alasan: 'NIM bisa naik saat suku bunga mulai naik, selama kredit macet belum meningkat.' },
      { kode: 'ENERGI_INFRA', alasan: 'Permintaan energi tinggi; tarif sebagian bisa disesuaikan.' },
    ],
    dirugikan: [
      { kode: 'PROPERTI', alasan: 'Paling sensitif terhadap ekspektasi kenaikan bunga.' },
      { kode: 'TELKO_TEKNOLOGI', alasan: 'Saham pertumbuhan dengan valuasi tinggi tertekan saat suku bunga diskonto naik.' },
      { kode: 'RETAIL', alasan: 'Biaya bahan baku naik lebih cepat dari kemampuan menaikkan harga.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'tetap', catatan: 'Pertahankan, tetapi mulai ambil untung dari saham yang sudah melampaui nilai wajar.' },
      { aset: 'Obligasi / SBN', arah: 'turun', catatan: 'Perpendek tenor; harga obligasi tenor panjang turun saat yield naik.' },
      { aset: 'Kas / deposito', arah: 'naik', catatan: 'Siapkan amunisi untuk fase berikutnya; bunga deposito mulai naik.' },
      { aset: 'Emas', arah: 'tetap', catatan: 'Lindung nilai inflasi; jangan berlebihan.' },
    ],
    langkah: ['Rotasi sebagian satelit dari properti/pertumbuhan ke komoditas dan bank besar.', 'Seimbangkan ulang ke bobot target, jual yang bobotnya membesar karena naik harga.', 'Perketat batas rugi di saham siklikal yang sudah naik tinggi.'],
    jebakan: ['Menganggap PER rendah di saham komoditas sebagai murah; laba sedang di puncak siklus.', 'Menambah utang (margin) karena pasar terasa aman.'],
  },
  {
    id: 'PENGETATAN', nama: 'Inflasi tinggi & suku bunga naik',
    ringkas: 'Inflasi di atas sasaran memaksa BI menaikkan suku bunga, sering bersamaan dengan The Fed. Biaya dana naik, daya beli tertekan, valuasi saham turun karena tingkat diskonto naik.',
    tanda: ['Inflasi (umum dan inti) di atas sasaran BI beberapa bulan.', 'BI rate naik beberapa kali berturut-turut.', 'Yield SBN 10Y naik.', 'Fed Funds dan UST10Y naik.', 'Keyakinan konsumen mulai turun.'],
    indikator: ['ID_CPI_YOY', 'ID_INFLASI_INTI', 'BI_RATE', 'SBN10Y', 'FED_FUNDS', 'UST10Y'],
    diuntungkan: [
      { kode: 'PERBANKAN', alasan: 'Bank dengan CASA tinggi menikmati yield kredit naik lebih cepat dari biaya dana (pilih yang kualitas kreditnya kuat).' },
      { kode: 'RETAIL', alasan: 'Hanya barang kebutuhan pokok dengan merek kuat yang bisa meneruskan kenaikan harga.' },
      { kode: 'PERTAMBANGAN', alasan: 'Bila inflasi berasal dari harga komoditas, produsen komoditas ikut diuntungkan.' },
      { kode: 'ASURANSI', alasan: 'Hasil investasi obligasi baru naik; klaim relatif stabil.' },
    ],
    dirugikan: [
      { kode: 'PROPERTI', alasan: 'Bunga KPR naik dan pembeli menunda; utang pengembang lebih mahal.' },
      { kode: 'PEMBIAYAAN', alasan: 'Biaya dana naik lebih cepat daripada bunga kredit yang sudah dikunci.' },
      { kode: 'TELKO_TEKNOLOGI', alasan: 'Valuasi pertumbuhan tertekan; perusahaan rugi kesulitan mencari dana.' },
      { kode: 'JASA', alasan: 'Konstruksi berutang tinggi menghadapi bunga mahal dan proyek tertunda.' },
      { kode: 'SEKURITAS', alasan: 'Volume transaksi dan IPO menurun.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'turun', catatan: 'Kurangi satelit siklikal domestik; inti difokuskan ke emiten dengan kas bersih dan kekuatan harga.' },
      { aset: 'Obligasi / SBN', arah: 'tetap', catatan: 'Tenor pendek atau obligasi tingkat bunga mengambang selagi bunga naik; tenor panjang dikumpulkan saat puncak bunga terlihat.' },
      { aset: 'Kas / deposito', arah: 'naik', catatan: 'Bunga deposito menarik dan menjaga daya tembak.' },
      { aset: 'Emas', arah: 'naik', catatan: 'Lindung nilai inflasi dan pelemahan rupiah.' },
    ],
    langkah: ['Periksa utang setiap emiten: utang bunga mengambang dan jatuh tempo dekat adalah risiko terbesar.', 'Ganti emiten berutang tinggi di sektor yang sama dengan emiten berkas bersih.', 'Mulai kumpulkan SBN tenor panjang ketika inflasi inti mulai turun walau BI belum memangkas.'],
    jebakan: ['Keluar total dari saham; puncak suku bunga sering menjadi titik beli terbaik.', 'Mengira semua bank untung; bank dengan dana mahal justru NIM-nya tertekan.'],
  },
  {
    id: 'PERLAMBATAN', nama: 'Perlambatan / resesi',
    ringkas: 'Pertumbuhan melemah, PHK dan kredit macet naik, laba emiten turun. Pasar saham biasanya sudah turun lebih dulu. Prioritas bergeser dari mencari pertumbuhan ke menjaga modal.',
    tanda: ['PMI di bawah 50 beberapa bulan.', 'Keyakinan konsumen turun mendekati/di bawah 100.', 'Penjualan ritel melemah.', 'Selisih UST 10Y–2Y terbalik (inversi) sebelumnya.', 'Harga komoditas turun karena permintaan lemah.', 'VIX naik.'],
    indikator: ['ID_PMI', 'ID_KEPERCAYAAN_KONSUMEN', 'ID_PENJUALAN_RITEL', 'UST_10Y2Y', 'VIX'],
    diuntungkan: [
      { kode: 'RETAIL', alasan: 'Kebutuhan pokok (makanan, minuman, rokok, kebutuhan rumah tangga) tetap dibeli.' },
      { kode: 'KESEHATAN', alasan: 'Permintaan farmasi dan rumah sakit relatif tidak tergantung siklus.' },
      { kode: 'ENERGI_INFRA', alasan: 'Menara telekomunikasi, utilitas, dan jalan tol dengan kontrak jangka panjang memberi arus kas stabil.' },
      { kode: 'TELKO_TEKNOLOGI', alasan: 'Telekomunikasi besar defensif; layanan data tetap dipakai.' },
    ],
    dirugikan: [
      { kode: 'PERTAMBANGAN', alasan: 'Harga komoditas jatuh saat permintaan global melemah.' },
      { kode: 'PEMBIAYAAN', alasan: 'Kredit macet naik paling cepat di segmen konsumer.' },
      { kode: 'PROPERTI', alasan: 'Penjualan rumah dan prapenjualan turun tajam.' },
      { kode: 'MANUFAKTUR', alasan: 'Utilisasi turun; biaya tetap menggerus margin.' },
      { kode: 'LOGISTIK', alasan: 'Volume angkutan turun dan tarif tertekan.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'turun', catatan: 'Tahan inti defensif; satelit siklikal dikurangi kecuali valuasinya sudah sangat murah.' },
      { aset: 'Obligasi / SBN', arah: 'naik', catatan: 'SBN tenor menengah–panjang diuntungkan saat BI mulai memangkas bunga.' },
      { aset: 'Kas / deposito', arah: 'naik', catatan: 'Siapkan dana untuk membeli saat valuasi sangat murah.' },
      { aset: 'Emas', arah: 'naik', catatan: 'Pelindung saat pasar panik.' },
    ],
    langkah: ['Uji ketahanan setiap emiten: bila laba turun 30%, apakah utang masih aman dan dividen masih dibayar?', 'Kumpulkan daftar saham berkualitas yang ingin dibeli beserta harga beli di Watchlist.', 'Mulai beli bertahap saat BI mulai memangkas bunga dan berita masih buruk, bukan menunggu kabar baik.'],
    jebakan: ['Menjual saham berkualitas di dasar karena takut.', 'Membeli saham siklikal karena PER terlihat tinggi lalu dikira mahal (laba sedang di dasar, PER wajar tinggi).'],
  },
  {
    id: 'PELONGGARAN', nama: 'Suku bunga turun / pelonggaran moneter',
    ringkas: 'Inflasi sudah jinak dan BI mulai menurunkan bunga, sering mengikuti The Fed. Ini fase ketika tingkat diskonto turun sehingga valuasi saham dan harga obligasi naik.',
    tanda: ['BI rate turun.', 'Fed Funds turun atau diperkirakan turun.', 'Yield SBN 10Y turun.', 'Inflasi di bawah atau dalam sasaran.', 'Rupiah stabil.'],
    indikator: ['BI_RATE', 'FED_FUNDS', 'SBN10Y', 'ID_CPI_YOY', 'USDIDR'],
    diuntungkan: [
      { kode: 'PROPERTI', alasan: 'Paling sensitif terhadap bunga KPR dan biaya utang.' },
      { kode: 'PEMBIAYAAN', alasan: 'Biaya dana turun lebih cepat dari bunga kredit yang sudah dikunci.' },
      { kode: 'PERBANKAN', alasan: 'Kredit naik dan biaya kredit turun; bank dengan dana mahal diuntungkan lebih besar.' },
      { kode: 'TELKO_TEKNOLOGI', alasan: 'Saham pertumbuhan berbasis arus kas jauh di depan naik nilainya.' },
      { kode: 'ENERGI_INFRA', alasan: 'Emiten infrastruktur berutang besar diuntungkan oleh refinancing lebih murah.' },
    ],
    dirugikan: [
      { kode: 'ASURANSI', alasan: 'Hasil investasi baru di obligasi turun.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'naik', catatan: 'Fokus ke sektor sensitif bunga dengan neraca sehat.' },
      { aset: 'Obligasi / SBN', arah: 'naik', catatan: 'Tenor panjang memberi kenaikan harga terbesar di awal siklus pelonggaran.' },
      { aset: 'Kas / deposito', arah: 'turun', catatan: 'Bunga deposito menurun; kunci tenor lebih panjang bila perlu kas.' },
      { aset: 'Emas', arah: 'tetap', catatan: 'Bunga riil turun biasanya mendukung emas.' },
    ],
    langkah: ['Periksa apakah penurunan bunga karena inflasi jinak (baik) atau karena ekonomi memburuk (gabungkan dengan skenario perlambatan).', 'Tambah bank dan properti bertahap; cek bahwa kredit macet tidak sedang naik.'],
    jebakan: ['Mengira penurunan bunga selalu positif; bila penyebabnya resesi, laba bisa turun lebih cepat daripada efek bunga murah.'],
  },
  {
    id: 'RUPIAH_LEMAH', nama: 'Rupiah melemah tajam / dana asing keluar',
    ringkas: 'Dolar AS menguat (DXY naik, yield AS naik) atau ada guncangan domestik, sehingga dana asing keluar dan rupiah melemah. BI sering menaikkan bunga untuk menahan rupiah.',
    tanda: ['USD/IDR naik cepat (mis. > 3–5% dalam sebulan).', 'DXY dan UST10Y naik.', 'Cadangan devisa turun karena intervensi BI.', 'Neraca dagang menyempit atau defisit.', 'Asing mencatat jual bersih di bursa.'],
    indikator: ['USDIDR', 'DXY', 'UST10Y', 'ID_CADEV', 'ID_NERACA_DAGANG'],
    diuntungkan: [
      { kode: 'PERTAMBANGAN', alasan: 'Pendapatan dalam dolar, sebagian biaya dalam rupiah (batubara, emas, nikel).' },
      { kode: 'PERKEBUNAN', alasan: 'CPO dijual dalam dolar atau ringgit; biaya mayoritas rupiah.' },
      { kode: 'MANUFAKTUR', alasan: 'Hanya eksportir dengan bahan baku lokal (tekstil ekspor, kertas, pengolahan ikan).' },
    ],
    dirugikan: [
      { kode: 'MANUFAKTUR', alasan: 'Importir bahan baku (farmasi, pakan ternak, otomotif, terigu) tertekan margin.' },
      { kode: 'KESEHATAN', alasan: 'Bahan baku obat sebagian besar diimpor.' },
      { kode: 'ENERGI_INFRA', alasan: 'Emiten dengan utang dolar tetapi pendapatan rupiah (sebagian infrastruktur dan menara).' },
      { kode: 'LOGISTIK', alasan: 'Maskapai dan pelayaran dengan sewa dan avtur dalam dolar.' },
      { kode: 'RETAIL', alasan: 'Barang impor dan elektronik naik harga; daya beli turun.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'turun', catatan: 'Geser ke eksportir; keluar dari emiten dengan utang valas tanpa lindung nilai.' },
      { aset: 'Obligasi / SBN', arah: 'turun', catatan: 'Yield SBN naik saat asing menjual; tunda menambah tenor panjang.' },
      { aset: 'Kas / deposito', arah: 'naik', catatan: 'Bunga cenderung naik.' },
      { aset: 'Valas / emas', arah: 'naik', catatan: 'Lindung nilai rupiah; dolar dan emas biasanya naik dalam rupiah.' },
    ],
    langkah: ['Cek eksposur kurs tiap emiten di halaman emiten (aset & utang valas, porsi ekspor).', 'Kurangi emiten importir dan berutang dolar, tambah eksportir komoditas yang neraca sehat.', 'Setelah rupiah stabil dan cadev pulih, kembalikan bobot; saham domestik yang jatuh dalam sering pulih paling cepat.'],
    jebakan: ['Membeli dolar di puncak kepanikan dengan porsi besar.', 'Mengira semua emiten tambang untung; yang berutang dolar dan biaya BBM tinggi bisa tetap tertekan.'],
  },
  {
    id: 'KOMODITAS_NAIK', nama: 'Harga komoditas melonjak',
    ringkas: 'Batubara, CPO, nikel, atau minyak naik tajam karena gangguan pasokan atau permintaan global. Indonesia sebagai eksportir komoditas biasanya mendapat surplus dagang, rupiah lebih stabil, dan laba emiten komoditas melonjak.',
    tanda: ['Harga batubara, CPO, nikel, atau minyak naik > 20–30% dari rata-rata setahun.', 'Neraca dagang surplus besar.', 'Cadangan devisa naik.'],
    indikator: ['BATUBARA_NEWC', 'CPO', 'NIKEL', 'BRENT', 'ID_NERACA_DAGANG', 'ID_CADEV'],
    diuntungkan: [
      { kode: 'PERTAMBANGAN', alasan: 'Laba naik berlipat karena biaya relatif tetap; dividen besar.' },
      { kode: 'PERKEBUNAN', alasan: 'Harga jual naik; perhatikan pungutan ekspor dan DMO yang bisa memotong manfaat.' },
      { kode: 'PERBANKAN', alasan: 'Bank di daerah penghasil komoditas dan penyalur kredit sektor ini ikut diuntungkan.' },
      { kode: 'LOGISTIK', alasan: 'Pelayaran dan angkutan komoditas mendapat volume dan tarif lebih tinggi.' },
    ],
    dirugikan: [
      { kode: 'MANUFAKTUR', alasan: 'Industri pengguna energi dan bahan baku (semen, kimia, makanan) menghadapi biaya naik.' },
      { kode: 'LOGISTIK', alasan: 'Maskapai dan angkutan yang membayar BBM tanpa bisa menaikkan tarif.' },
      { kode: 'RETAIL', alasan: 'Konsumen menghadapi harga pangan dan energi lebih tinggi.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'tetap', catatan: 'Tambah komoditas sebagai satelit, bukan inti; siklusnya bisa berbalik cepat.' },
      { aset: 'Obligasi / SBN', arah: 'tetap', catatan: 'Rupiah relatif terjaga, tetapi inflasi bisa naik bila harga BBM dalam negeri disesuaikan.' },
      { aset: 'Kas / deposito', arah: 'tetap', catatan: 'Simpan sebagian dividen komoditas sebagai kas, jangan langsung diputar ulang ke sektor yang sama.' },
      { aset: 'Emas', arah: 'tetap', catatan: 'Netral.' },
    ],
    langkah: ['Hitung laba dengan harga komoditas normal (rata-rata 5–10 tahun), bukan harga saat ini, untuk menilai valuasi.', 'Ambil untung bertahap saat harga komoditas jauh di atas biaya marjinal produsen dan berita sudah ramai.', 'Pilih produsen berbiaya rendah dengan cadangan panjang dan kebijakan dividen jelas.'],
    jebakan: ['Masuk di puncak karena PER terlihat sangat rendah.', 'Mengabaikan kebijakan pemerintah (DMO, bea keluar, larangan ekspor) yang bisa berubah mendadak.'],
  },
  {
    id: 'PANIK', nama: 'Kepanikan pasar / krisis',
    ringkas: 'Guncangan mendadak (pandemi, krisis keuangan, perang, gejolak politik) membuat hampir semua saham jatuh bersamaan. Korelasi naik, likuiditas menipis. Fase ini menguji rencana, bukan prediksi.',
    tanda: ['VIX melonjak (mis. > 30).', 'IHSG turun > 15–20% dalam waktu singkat.', 'Rupiah melemah cepat dan yield SBN melonjak.', 'Berita didominasi kata krisis; dana asing keluar besar.'],
    indikator: ['VIX', 'IHSG', 'USDIDR', 'SBN10Y', 'EMAS'],
    diuntungkan: [
      { kode: 'RETAIL', alasan: 'Kebutuhan pokok paling cepat pulih secara laba.' },
      { kode: 'KESEHATAN', alasan: 'Terutama bila krisis berkaitan dengan kesehatan.' },
      { kode: 'PERBANKAN', alasan: 'Bank terbesar dengan modal tebal sering menjadi yang pertama dibeli kembali oleh asing.' },
    ],
    dirugikan: [
      { kode: 'JASA', alasan: 'Emiten kecil berutang tinggi berisiko gagal bayar.' },
      { kode: 'PROPERTI', alasan: 'Likuiditas rendah, penjualan berhenti.' },
      { kode: 'SEKURITAS', alasan: 'Turun bersama pasar; risiko kredit margin nasabah.' },
    ],
    alokasi: [
      { aset: 'Saham', arah: 'tetap', catatan: 'Jangan panik menjual inti berkualitas; beli bertahap dari kas yang memang disiapkan.' },
      { aset: 'Obligasi / SBN', arah: 'tetap', catatan: 'Yield tinggi bisa menjadi kesempatan mengunci kupon.' },
      { aset: 'Kas / deposito', arah: 'turun', catatan: 'Kas yang disiapkan sebelumnya dipakai bertahap, bukan sekaligus.' },
      { aset: 'Emas', arah: 'tetap', catatan: 'Bila naik tajam, bisa dipakai sebagai sumber dana pembelian saham.' },
    ],
    langkah: ['Pastikan dana darurat aman dan tidak ada utang margin.', 'Bagi kas menjadi 3–4 tahap pembelian dengan jarak waktu atau penurunan harga yang ditentukan di awal.', 'Prioritaskan emiten dominan dengan kas bersih yang turun karena sentimen, bukan karena bisnisnya rusak.'],
    jebakan: ['Memakai margin atau seluruh kas di hari pertama.', 'Menjual karena harga turun padahal tesis bisnis tidak berubah.', 'Membeli emiten yang turun paling dalam tanpa mengecek apakah ia bisa bertahan.'],
  },
]
