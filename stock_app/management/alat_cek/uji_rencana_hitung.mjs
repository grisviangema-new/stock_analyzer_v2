// Uji hitungan watchlist/skenario/rencana (frontend). Jalankan dari folder proyek: node --experimental-strip-types stock_app/management/alat_cek/uji_rencana_hitung.mjs
import * as R from '../../../frontend/src/lib/rencanaHitung.ts'
let n = 0; const ok = (nm, c) => { if (!c) { console.log('GAGAL', nm); process.exitCode = 1 } else n++ }
ok('angkaInput', R.angkaInput('1.250') === 1250 && R.angkaInput('1.250,5') === 1250.5 && R.angkaInput('1250.5') === 1250.5 && R.angkaInput('') === null && R.angkaInput('abc') === null && R.angkaInput('12.345.678') === 12345678)
ok('teksInput', R.teksInput('1500.00') === '1500' && R.teksInput('1500.50') === '1500.5' && R.teksInput(null) === '' && R.teksInput('x') === '')
ok('jarakPersen', R.jarakPersen(100, 110) === 10 && R.jarakPersen(200, 150) === -25 && R.jarakPersen(null, 1) === null && R.jarakPersen(0, 1) === null)
ok('jarakKeCutLoss', R.jarakKeCutLoss(100, 90) === 10 && R.jarakKeCutLoss(88, 90) < 0 && R.jarakKeCutLoss(null, 90) === null)
ok('rasio', R.rasioRisikoImbalan(100, 90, 130) === 3 && R.rasioRisikoImbalan(100, 110, 130) === null && R.rasioRisikoImbalan(100, 90, 95) === null && R.rasioRisikoImbalan(100, null, 130) === null)
ok('nilai harapan', R.nilaiHarapan([{ harga: 80, peluang: 25 }, { harga: 100, peluang: 50 }, { harga: 130, peluang: 25 }]).nilai === 102.5)
ok('nilai harapan: tanpa peluang diabaikan', R.nilaiHarapan([{ harga: 80, peluang: 20 }, { harga: 100, peluang: null }]).nilai === 80 && R.nilaiHarapan([{ harga: 80, peluang: null }]).nilai === null)
ok('cekSkenario urutan', Object.keys(R.cekSkenario({ BEAR: 70, BASE: 100, BULL: 140 }, {})).length === 0 && 'BASE' in R.cekSkenario({ BEAR: 120, BASE: 100 }, {}) && 'BULL' in R.cekSkenario({ BEAR: 70, BULL: 60 }, {}))
ok('cekSkenario peluang', Object.keys(R.cekSkenario({}, { BEAR: 30, BASE: 50, BULL: 20 })).length === 0 && 'peluang' in R.cekSkenario({}, { BEAR: 30, BASE: 50, BULL: 30 }))
ok('rencana benar lolos', Object.keys(R.cekUrutanRencana(90, 100, 80, 120, 150)).length === 0 && Object.keys(R.cekUrutanRencana(null, null, null, null, null)).length === 0)
const g = R.cekUrutanRencana(100, 90, 105, 80, 70)
ok('rencana salah', 'zona_beli_atas' in g && 'harga_cut_loss' in g && 'target_1' in g && 'target_2' in g)
ok('watchlist urutan', Object.keys(R.cekUrutanWatchlist(100, 90, 130)).length === 0 && 'harga_cut_loss' in R.cekUrutanWatchlist(100, 100, 130) && 'harga_target_jual' in R.cekUrutanWatchlist(100, null, 100) && 'harga_cut_loss' in R.cekUrutanWatchlist(null, 150, 120))
console.log(n, 'uji rencanaHitung lolos')
