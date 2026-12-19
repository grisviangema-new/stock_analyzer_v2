// Panduan belajar bertahap untuk meningkatkan pemahaman analisis saham.
// Setiap topik punya latihan yang bisa langsung dikerjakan di app ini (`tautan` = rute hash app).

export type TingkatBelajar = 'Dasar' | 'Menengah' | 'Lanjut'

export interface TopikBelajar {
  judul: string
  tingkat: TingkatBelajar
  pahami: string[]
  latihan: string
  tautan?: string
}

export interface JalurBelajar {
  id: string
  nama: string
  tujuan: string
  topik: TopikBelajar[]
  bacaan: string[]
  sumber: string[]
}

export const RUTINITAS: { kapan: string; isi: string[] }[] = [
  { kapan: 'Setiap minggu (± 30 menit)', isi: [
    'Buka Makro & Sektor: catat 3 indikator yang bergerak paling besar dan tebak dampaknya ke sektor mana.',
    'Baca keterbukaan informasi IDX untuk emiten di portofolio dan watchlist.',
    'Tulis satu paragraf "apa yang berubah minggu ini" di catatan pribadi.',
  ] },
  { kapan: 'Setiap bulan', isi: [
    'Ikuti rilis BPS (inflasi, neraca dagang) dan hasil Rapat Dewan Gubernur BI; isi nilainya di Data Manual.',
    'Bandingkan kondisi makro dengan skenario di tab Portofolio & Makro; apakah skenario Anda berubah?',
    'Analisis satu emiten baru secara lengkap memakai checklist Panduan Sektor.',
  ] },
  { kapan: 'Setiap kuartal', isi: [
    'Saat laporan keuangan keluar: bandingkan hasil dengan proyeksi Anda (menu Proyeksi vs Aktual di halaman emiten).',
    'Tinjau ulang portofolio: bobot vs target, alasan setiap posisi masih berlaku atau tidak.',
    'Catat satu kesalahan dan satu keputusan yang tepat beserta alasannya (jurnal keputusan).',
  ] },
]

export const JALUR: JalurBelajar[] = [
  {
    id: 'MAKRO', nama: 'Makroekonomi',
    tujuan: 'Memahami bagaimana suku bunga, inflasi, kurs, pertumbuhan ekonomi, dan komoditas memengaruhi laba emiten dan valuasi pasar.',
    topik: [
      { judul: 'Mesin ekonomi & siklus bisnis', tingkat: 'Dasar',
        pahami: ['PDB = konsumsi + investasi + belanja pemerintah + ekspor bersih; konsumsi rumah tangga ± setengah PDB Indonesia.', 'Fase siklus: pemulihan, ekspansi, perlambatan, resesi, dan sektor yang biasanya unggul di tiap fase.', 'Perbedaan indikator mendahului (PMI, keyakinan konsumen, kurva yield), bersamaan (penjualan ritel), dan tertinggal (inflasi, pengangguran).'],
        latihan: 'Di halaman Makro & Sektor, kelompokkan indikator yang ada ke mendahului/bersamaan/tertinggal, lalu tentukan fase siklus saat ini.', tautan: '/makro' },
      { judul: 'Suku bunga & kebijakan moneter', tingkat: 'Dasar',
        pahami: ['Cara BI rate memengaruhi bunga kredit, deposito, dan yield SBN.', 'Hubungan suku bunga dengan valuasi: bunga naik → tingkat diskonto naik → PER wajar turun.', 'Peran The Fed dan selisih bunga Indonesia–AS terhadap arus dana asing.'],
        latihan: 'Lihat grafik BI_RATE, SBN10Y, dan UST10Y 2 tahun terakhir. Catat kapan selisih SBN10Y–UST10Y menyempit dan apa yang terjadi pada USD/IDR.', tautan: '/makro' },
      { judul: 'Inflasi', tingkat: 'Dasar',
        pahami: ['Inflasi umum vs inflasi inti vs harga bergejolak (pangan) vs harga diatur pemerintah (BBM, listrik).', 'Sasaran inflasi BI dan reaksi BI bila inflasi keluar dari sasaran.', 'Siapa yang mampu meneruskan kenaikan biaya ke konsumen (pricing power).'],
        latihan: 'Bandingkan ID_CPI_YOY dan ID_INFLASI_INTI. Bila inflasi umum naik tetapi inti stabil, apa kira-kira penyebabnya dan apakah BI perlu bereaksi?', tautan: '/makro' },
      { judul: 'Kurs, neraca pembayaran & cadangan devisa', tingkat: 'Menengah',
        pahami: ['Neraca perdagangan, transaksi berjalan, dan arus modal portofolio.', 'Mengapa rupiah sensitif terhadap DXY dan yield AS.', 'Dampak kurs ke emiten: eksportir, importir, utang valas, dan lindung nilai.'],
        latihan: 'Pilih satu emiten importir dan satu eksportir; di halaman emitennya baca eksposur kurs. Hitung dampak kasar bila rupiah melemah 10%.', tautan: '/emiten' },
      { judul: 'Komoditas & ekonomi Indonesia', tingkat: 'Menengah',
        pahami: ['Ketergantungan ekspor pada batubara, CPO, nikel; dampaknya ke neraca dagang dan APBN.', 'Kebijakan DMO, bea keluar, larangan ekspor bahan mentah (hilirisasi).', 'Siklus komoditas: harga tinggi → investasi pasokan → harga turun.'],
        latihan: 'Bandingkan BATUBARA_NEWC dengan laba emiten batubara di halaman Banding selama 5 tahun; berapa jeda waktunya?', tautan: '/banding' },
      { judul: 'Kebijakan fiskal & APBN', tingkat: 'Lanjut',
        pahami: ['Defisit APBN, pembiayaan lewat SBN, dan dampaknya ke yield.', 'Belanja infrastruktur, subsidi energi, bansos: sektor mana yang menerima.', 'Perubahan pajak (PPN, cukai rokok, royalti tambang) dan dampaknya ke margin.'],
        latihan: 'Pilih satu kebijakan fiskal terbaru (mis. kenaikan cukai atau PPN). Tuliskan emiten yang terdampak dan perkirakan dampaknya ke margin.' },
      { judul: 'Membaca kondisi global', tingkat: 'Lanjut',
        pahami: ['Kurva yield AS (inversi 10Y–2Y) sebagai sinyal resesi.', 'Ekonomi China sebagai pembeli utama komoditas Indonesia.', 'Sentimen risiko global (VIX) dan arus dana ke pasar berkembang.'],
        latihan: 'Amati UST_10Y2Y, VIX, dan indeks Asia di Makro & Sektor; tulis skenario makro yang Anda anggap paling mungkin 6 bulan ke depan dan simpan untuk dicek nanti.', tautan: '/makro' },
    ],
    bacaan: ['Ray Dalio, video "How the Economic Machine Works" (gratis di YouTube).', 'Howard Marks, "Mastering the Market Cycle".', 'Laporan Kebijakan Moneter dan Tinjauan Kebijakan Moneter Bank Indonesia (ringkas dan berbahasa Indonesia).'],
    sumber: ['Bank Indonesia (bi.go.id): hasil RDG, statistik ekonomi dan keuangan (SEKI), cadangan devisa.', 'BPS (bps.go.id): Berita Resmi Statistik inflasi, neraca dagang, PDB.', 'Kemenkeu: APBN KiTa; DJPPR: lelang dan yield SBN.', 'FRED (fred.stlouisfed.org) untuk data AS dan global.'],
  },
  {
    id: 'MIKRO', nama: 'Mikro: analisis bisnis',
    tujuan: 'Memahami bagaimana sebuah perusahaan menghasilkan uang, seberapa kuat posisinya terhadap pesaing, dan seberapa baik manajemennya.',
    topik: [
      { judul: 'Model bisnis', tingkat: 'Dasar',
        pahami: ['Siapa pelanggan, apa yang dijual, bagaimana harga ditentukan, dan bagaimana kas masuk.', 'Pendapatan = volume × harga; biaya tetap vs biaya variabel.', 'Segmen usaha dan kontribusi masing-masing ke laba.'],
        latihan: 'Pilih satu emiten, buka tab bisnis dan segmen di halamannya, lalu tulis model bisnisnya dalam 5 kalimat tanpa istilah teknis.', tautan: '/emiten' },
      { judul: 'Keunggulan kompetitif (moat)', tingkat: 'Dasar',
        pahami: ['Sumber moat: merek, biaya terendah, efek jaringan, biaya pindah, izin/lisensi, skala.', 'Tanda moat di angka: margin dan ROIC tinggi yang stabil bertahun-tahun.', 'Lima kekuatan Porter: pemasok, pembeli, pendatang baru, substitusi, persaingan.'],
        latihan: 'Bandingkan margin dan ROE tiga emiten satu subsektor di halaman Banding; siapa yang paling konsisten dan mengapa?', tautan: '/banding' },
      { judul: 'Pendorong khusus sektor (KPI)', tingkat: 'Menengah',
        pahami: ['Setiap sektor punya metrik operasional sendiri (NIM bank, ASP & strip ratio batubara, marketing sales properti, SSSG ritel).', 'KPI operasional sering bergerak lebih dulu dari laba.'],
        latihan: 'Buka Panduan Sektor untuk sektor emiten yang Anda pegang, lalu catat KPI-nya di menu Kinerja KPI selama 4 kuartal.', tautan: '/kpi' },
      { judul: 'Manajemen & tata kelola', tingkat: 'Menengah',
        pahami: ['Rekam jejak alokasi modal: akuisisi, dividen, buyback, rights issue.', 'Struktur kepemilikan, pengendali, transaksi pihak berelasi.', 'Apakah manajemen menepati panduan yang mereka berikan.'],
        latihan: 'Di halaman emiten, baca timeline aksi korporasi dan kepemilikan 3 tahun terakhir. Adakah kejadian yang merugikan pemegang saham minoritas?', tautan: '/emiten' },
      { judul: 'Siklus industri & posisi emiten', tingkat: 'Lanjut',
        pahami: ['Kapasitas industri, pemain baru, dan harga jual.', 'Kategori Lynch (slow grower, stalwart, fast grower, cyclical, turnaround, asset play) dan cara menilainya.', 'Bagaimana tesis berubah seiring siklus.'],
        latihan: 'Tentukan kategori Lynch untuk setiap saham di portofolio Anda; apakah cara Anda menilai (dan menjual) sudah sesuai kategorinya?', tautan: '/watchlist' },
    ],
    bacaan: ['Peter Lynch, "One Up on Wall Street" (dasar kategori jenis saham di app ini).', 'Philip Fisher, "Common Stocks and Uncommon Profits".', 'Pat Dorsey, "The Little Book That Builds Wealth" (tentang moat).', 'Michael Porter, "Competitive Strategy".'],
    sumber: ['Laporan tahunan dan paparan publik emiten (idx.co.id, situs hubungan investor).', 'Transkrip/presentasi analyst meeting emiten.', 'Data industri: asosiasi (Gaikindo, REI, GAPKI, APBI) dan statistik OJK.'],
  },
  {
    id: 'LAPKEU', nama: 'Laporan keuangan',
    tujuan: 'Mampu membaca tiga laporan utama, menilai kualitas laba, dan mendeteksi tanda bahaya akuntansi.',
    topik: [
      { judul: 'Tiga laporan utama dan hubungannya', tingkat: 'Dasar',
        pahami: ['Laba rugi, neraca, arus kas, dan cara ketiganya terhubung.', 'Laporan kuartalan bersifat kumulatif (Q2 = 6 bulan).', 'Perbedaan laba bersih, laba usaha, EBITDA, dan laba yang diatribusikan ke pemilik induk.'],
        latihan: 'Buka tren keuangan satu emiten dan cocokkan: kenaikan laba ditahan di neraca sama dengan laba dikurangi dividen?', tautan: '/emiten' },
      { judul: 'Kualitas laba & arus kas', tingkat: 'Menengah',
        pahami: ['Arus kas operasi vs laba bersih; modal kerja (piutang, persediaan, utang usaha).', 'Pos sekali jalan: selisih kurs, nilai wajar, penjualan aset.', 'Arus kas bebas dan kebutuhan capex.'],
        latihan: 'Cari satu emiten yang labanya naik tetapi arus kas operasinya turun 2 tahun berturut-turut. Temukan penyebabnya di catatan laporan keuangan.', tautan: '/screener' },
      { judul: 'Neraca & ketahanan', tingkat: 'Menengah',
        pahami: ['Utang berbunga, jatuh tempo, mata uang, dan bunga mengambang/tetap.', 'Rasio likuiditas dan interest coverage.', 'Aset tak berwujud dan goodwill.'],
        latihan: 'Untuk setiap saham di portofolio, catat DER, interest coverage, dan porsi utang valas. Mana yang paling rentan bila BI rate naik 1%?', tautan: '/watchlist' },
      { judul: 'Tanda bahaya akuntansi', tingkat: 'Lanjut',
        pahami: ['Piutang tumbuh jauh lebih cepat dari pendapatan.', 'Kapitalisasi biaya yang agresif, perubahan kebijakan akuntansi, pergantian auditor.', 'Transaksi pihak berelasi besar dan pinjaman ke pemegang saham.'],
        latihan: 'Pakai OCR/catatan PDF di app untuk membaca catatan pihak berelasi satu emiten; berapa porsi pendapatan dan piutang dari pihak berelasi?', tautan: '/emiten' },
    ],
    bacaan: ['Howard Schilit, "Financial Shenanigans".', 'Martin Fridson & Fernando Alvarez, "Financial Statement Analysis".', 'PSAK (IAI) untuk standar akuntansi Indonesia bila perlu rujukan teknis.'],
    sumber: ['Laporan keuangan di idx.co.id (PDF dan XBRL/Excel yang diimpor app).', 'Catatan atas laporan keuangan, terutama segmen, pihak berelasi, dan peristiwa setelah periode pelaporan.'],
  },
  {
    id: 'VALUASI', nama: 'Valuasi',
    tujuan: 'Mampu menentukan rentang nilai wajar dan membedakan saham bagus dari investasi bagus (harga yang tepat).',
    topik: [
      { judul: 'Rasio relatif', tingkat: 'Dasar',
        pahami: ['PER, PBV, EV/EBITDA, yield dividen, dan kapan masing-masing cocok.', 'Membandingkan dengan sejarah emiten sendiri dan pesaing.', 'PEG: menghubungkan PER dengan pertumbuhan.'],
        latihan: 'Di Screener, cari 5 emiten PER rendah; untuk masing-masing jelaskan apakah murah karena salah harga atau karena laba sedang di puncak.', tautan: '/screener' },
      { judul: 'Nilai wajar berbasis arus kas & dividen', tingkat: 'Menengah',
        pahami: ['DCF sederhana: arus kas bebas, tingkat diskonto, pertumbuhan terminal.', 'Gordon growth untuk emiten pembagi dividen stabil.', 'PBV wajar = (ROE − g) / (r − g) untuk bank.'],
        latihan: 'Gunakan panel Nilai Wajar di halaman emiten, ubah asumsi pertumbuhan ±2% dan biaya modal ±1%; seberapa sensitif nilainya?', tautan: '/emiten' },
      { judul: 'Valuasi siklikal & normalisasi', tingkat: 'Lanjut',
        pahami: ['Laba normal sepanjang siklus vs laba puncak/dasar.', 'Valuasi berbasis aset (NAV, replacement cost) untuk properti dan tambang.', 'Margin of safety dan skenario bull/base/bear.'],
        latihan: 'Untuk satu emiten komoditas, hitung laba rata-rata 7–10 tahun dan terapkan PER historisnya. Bandingkan dengan harga sekarang.', tautan: '/banding' },
    ],
    bacaan: ['Aswath Damodaran, "The Little Book of Valuation" (kuliah gratis di situs dan YouTube-nya).', 'McKinsey, "Valuation: Measuring and Managing the Value of Companies".', 'Benjamin Graham, "The Intelligent Investor" (bab margin of safety).'],
    sumber: ['Data premi risiko pasar per negara di situs Damodaran (pages.stern.nyu.edu/~adamodar).', 'Yield SBN 10 tahun sebagai dasar suku bunga bebas risiko Indonesia.'],
  },
  {
    id: 'PORTOFOLIO', nama: 'Manajemen portofolio & risiko',
    tujuan: 'Mampu menyusun portofolio yang sesuai tujuan, mengatur ukuran posisi, dan menyeimbangkan ulang secara disiplin.',
    topik: [
      { judul: 'Alokasi aset & diversifikasi', tingkat: 'Dasar',
        pahami: ['Kas, deposito, SBN, reksa dana, saham, emas, valas: imbal hasil dan risiko masing-masing.', 'Diversifikasi antar sektor yang tidak bergerak bersamaan.', 'Dana darurat di luar portofolio investasi.'],
        latihan: 'Isi seluruh aset Anda (termasuk aset lain) di Watchlist & Portofolio, lalu bandingkan alokasi saat ini dengan alokasi target.', tautan: '/watchlist' },
      { judul: 'Ukuran posisi & batas rugi', tingkat: 'Menengah',
        pahami: ['Bobot maksimal per saham dan per sektor.', 'Risiko per posisi = bobot × potensi turun.', 'Batas rugi berbasis tesis (bisnis berubah) vs berbasis harga.'],
        latihan: 'Untuk setiap posisi, tulis di rencana watchlist: alasan beli, harga yang membuat Anda menambah, dan kondisi yang membuat Anda keluar.', tautan: '/watchlist' },
      { judul: 'Rotasi sektor mengikuti makro', tingkat: 'Lanjut',
        pahami: ['Pola inti–satelit.', 'Sektor yang unggul di tiap fase siklus dan alasannya.', 'Perubahan bertahap dan pencatatan keputusan.'],
        latihan: 'Kerjakan tab Portofolio & Makro: pilih skenario saat ini dan tulis 3 perubahan bobot yang akan Anda lakukan beserta indikator pemicunya.', tautan: '/panduan/PORTOFOLIO' },
    ],
    bacaan: ['Burton Malkiel, "A Random Walk Down Wall Street".', 'Howard Marks, "The Most Important Thing".', 'William Bernstein, "The Intelligent Asset Allocator".'],
    sumber: ['OJK dan situs penerbit untuk prospektus reksa dana/obligasi.', 'Situs Kemenkeu/DJPPR untuk SBN ritel (ORI, SBR, ST, SR).'],
  },
  {
    id: 'LAINNYA', nama: 'Psikologi, aturan pasar & teknikal dasar',
    tujuan: 'Menghindari kesalahan perilaku yang paling mahal, memahami aturan main bursa Indonesia, dan memakai analisis teknikal sebatas alat bantu waktu masuk/keluar.',
    topik: [
      { judul: 'Bias perilaku', tingkat: 'Dasar',
        pahami: ['Bias konfirmasi, jangkar harga beli, rasa takut rugi (loss aversion), ikut-ikutan (FOMO), terlalu percaya diri.', 'Mengapa jurnal keputusan membantu.'],
        latihan: 'Tulis jurnal untuk 3 keputusan terakhir: apa alasannya saat itu, apa hasilnya, dan apakah alasannya benar (bukan hanya hasilnya).' },
      { judul: 'Aturan bursa & aksi korporasi', tingkat: 'Dasar',
        pahami: ['Lot, fraksi harga, auto rejection, papan pemantauan khusus, suspensi.', 'Dividen (cum/ex date), stock split, right issue, tender offer, go private.', 'Free float dan risiko saham tidak likuid.'],
        latihan: 'Ambil satu aksi korporasi di timeline emiten dan hitung dampaknya ke nilai kepemilikan Anda (mis. rights issue tanpa ikut serta).', tautan: '/emiten' },
      { judul: 'Teknikal dasar', tingkat: 'Menengah',
        pahami: ['Tren, support/resistance, rata-rata bergerak, volume.', 'Teknikal untuk mengatur waktu, fundamental untuk memilih saham.', 'Aliran dana asing dan broker sebagai informasi tambahan, bukan dasar keputusan.'],
        latihan: 'Lihat grafik harga emiten di watchlist; tandai area harga di mana Anda akan membeli bertahap, lalu simpan sebagai harga masuk di rencana.', tautan: '/watchlist' },
      { judul: 'Pajak & biaya investasi', tingkat: 'Menengah',
        pahami: ['PPh final penjualan saham, pajak dividen dan ketentuan pembebasannya bila diinvestasikan kembali, pajak kupon obligasi dan bunga deposito.', 'Biaya transaksi dan dampaknya bila terlalu sering berganti posisi.'],
        latihan: 'Hitung total biaya transaksi dan pajak setahun terakhir dibanding imbal hasil portofolio Anda.' },
    ],
    bacaan: ['Daniel Kahneman, "Thinking, Fast and Slow".', 'Morgan Housel, "The Psychology of Money".', 'John Murphy, "Technical Analysis of the Financial Markets" (rujukan teknikal).'],
    sumber: ['IDX (idx.co.id): peraturan perdagangan dan keterbukaan informasi.', 'KSEI (akses AKSes) untuk memeriksa kepemilikan efek Anda sendiri.', 'Peraturan pajak terbaru dari DJP (pajak.go.id).'],
  },
]
