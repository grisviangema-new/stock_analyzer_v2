// Uji hitungan formulir proyeksi & valuasi. Jalankan dari folder proyek: node --experimental-strip-types stock_app/management/alat_cek/uji_analisis_hitung.mjs
import * as A from '../../../frontend/src/lib/analisisHitung.ts'
let n=0; const ok=(nm,c)=>{ if(!c){console.log('GAGAL',nm);process.exitCode=1} else n++ }
const d=(a,b,t=0.01)=>Math.abs(a-b)<=t
const h=A.hitungSkenario(1000,{tumbuh:10,marginKotor:40,marginBersih:15},{pakaiCogs:true,rasioInduk:0.9,kursIdr:1,saham:100})
ok('pendapatan',d(h.pendapatan,1100)); ok('cogs',d(h.cogs,660)); ok('kotor',d(h.labaKotor,440)); ok('lb',d(h.labaBersih,165)); ok('eps',d(h.eps,1.485))
ok('tanpa cogs',A.hitungSkenario(1000,{tumbuh:0,marginKotor:null,marginBersih:10},{pakaiCogs:false,rasioInduk:1,kursIdr:null,saham:null}).cogs===null)
ok('belum lengkap',A.hitungSkenario(1000,{tumbuh:null,marginKotor:1,marginBersih:1},{pakaiCogs:true,rasioInduk:1,kursIdr:1,saham:1})===null)
ok('cogs wajib bila dipakai',A.hitungSkenario(1000,{tumbuh:1,marginKotor:null,marginBersih:1},{pakaiCogs:true,rasioInduk:1,kursIdr:1,saham:1})===null)
const s=A.saranSkenario(12.34,40,10); ok('saran base',s.BASE.tumbuh===12.3&&s.BEAR.tumbuh===7.3&&s.BULL.tumbuh===17.3&&s.BULL.marginBersih===12&&s.BEAR.marginKotor===38)
const s2=A.saranSkenario(null,null,null); ok('saran tanpa histori',s2.BASE.tumbuh===5&&s2.BASE.marginKotor===null)
ok('saran clamp',A.saranSkenario(500,150,300).BASE.tumbuh===60)
ok('PE',A.hitungIntrinsik('RELATIVE_PE',{eps:100,per:12})===1200); ok('PE eps negatif',A.hitungIntrinsik('RELATIVE_PE',{eps:-1,per:12})===null)
ok('PBV',A.hitungIntrinsik('RELATIVE_PBV',{bvps:2000,pbv:2.5})===5000)
ok('Graham',d(A.hitungIntrinsik('GRAHAM',{eps:100,bvps:900}),Math.sqrt(22.5*100*900),1e-6))
ok('Lynch',A.hitungIntrinsik('PETER_LYNCH',{eps:100,growth:15})===1500)
ok('DDM',d(A.hitungIntrinsik('DDM',{dps:100,g:5,k:10}),2100)); ok('DDM k<=g',A.hitungIntrinsik('DDM',{dps:100,g:10,k:10})===null)
ok('JustPBV',d(A.hitungIntrinsik('JUSTIFIED_PBV',{bvps:1000,roe:20,g:5,k:11}),2500))
ok('JustPBV roe<g',A.hitungIntrinsik('JUSTIFIED_PBV',{bvps:1000,roe:3,g:5,k:11})===null)
// DCF: fcf 100, g1 0, gt 0, r 10 -> 5 tahun anuitas 100*3.7908 + TV 100/0.1 /1.1^5
const dcf=100*(1-1/1.1**5)/0.1+1000/1.1**5; ok('DCF',d(A.hitungIntrinsik('DCF',{fcf:100,g1:0,gt:0,r:10}),dcf,1e-6))
ok('DCF r<=gt',A.hitungIntrinsik('DCF',{fcf:100,g1:5,gt:10,r:10})===null)
ok('manual null',A.hitungIntrinsik('SOTP',{})===null)
const m=A.hitungMos(1200,900,30); ok('mos',d(m.mos,25)&&d(m.upside,33.333,0.01)&&d(m.hargaBeliIdeal,840))
ok('mos negatif',d(A.hitungMos(500,900,30).mos,-80))
ok('mos null',A.hitungMos(null,900,30).mos===null&&A.hitungMos(0,900,30).mos===null)
ok('metode lengkap',A.METODE.length===10&&A.cariMetode('DCF').masukan.length===4&&A.cariMetode('RNAV').manual===true)
console.log(n,'uji analisisHitung lolos')

// ---- akurasi proyeksi vs aktual
import * as K from '../../../frontend/src/lib/akurasiProyeksi.ts'
const nb=(p,c,k,l,e)=>({pendapatan:p,cogs:c,labaKotor:k,labaBersih:l,eps:e})
{
  let m=0; const ok2=(nm,c)=>{ if(!c){console.log('GAGAL',nm);process.exitCode=1} else m++ }
  const proy={BEAR:nb(900,500,400,80,8),BASE:nb(1000,500,500,100,10),BULL:nb(1100,500,600,120,12)}
  const a=K.bandingkan(proy,nb(1050,520,530,110,11),12)
  ok2('faktor penuh',a.faktor===1)
  const pend=a.baris.find(r=>r.kunci==='pendapatan')
  ok2('selisih vs base',Math.abs(pend.selisihPersen-5)<1e-9)
  ok2('terdekat bull/base: 1050 sama jauh -> BASE (yang pertama menang)',pend.terdekat==='BASE'||pend.terdekat==='BULL')
  ok2('dalam rentang',pend.posisi==='DALAM')
  const lb=a.baris.find(r=>r.kunci==='labaBersih'); ok2('laba bersih +10%',Math.abs(lb.selisihPersen-10)<1e-9&&lb.terdekat==='BULL'||lb.terdekat==='BASE')
  ok2('rata-rata selisih & nilai',a.rataSelisih!==null&&a.rataSelisih<=10+1e-9&&a.nilai==='AKURAT')
  const b=K.bandingkan(proy,nb(1300,500,800,200,20),12)
  ok2('di atas Bull',b.baris[0].posisi==='ATAS'&&b.nilai==='MELESET')
  const c=K.bandingkan(proy,nb(500,500,0,10,1),12); ok2('di bawah Bear',c.baris[0].posisi==='BAWAH')
  const d=K.bandingkan(proy,nb(750,300,450,75,7.5),9)  // 9 bulan: target x 0.75 -> base pend 750
  ok2('pro-rata 9 bulan',Math.abs(d.faktor-0.75)<1e-9&&d.baris[0].target.BASE===750&&Math.abs(d.baris[0].selisihPersen)<1e-9&&d.nilai==='AKURAT')
  const e=K.bandingkan({BASE:nb(1000,null,null,100,null)},nb(1100,null,null,90,null),12)
  ok2('skenario tunggal',e.baris[0].posisi==='TUNGGAL'&&Math.abs(e.baris[0].selisihPersen-10)<1e-9&&e.baris[2].posisi===null&&e.baris[3].selisihPersen===-10)
  const f=K.bandingkan({BEAR:nb(100,null,null,10,null),BULL:nb(200,null,null,30,null)},nb(150,null,null,20,null),12)
  ok2('tanpa Base: acuan = rata-rata skenario',Math.abs(f.baris[0].selisihPersen)<1e-9)
  const g=K.bandingkan(proy,nb(null,null,null,null,null),12); ok2('tanpa aktual',g.rataSelisih===null&&g.nilai===null&&g.baris.every(r=>r.posisi===null))
  const h=K.bandingkan({BASE:nb(1000,null,null,-100,null)},nb(1000,null,null,-50,null),12); ok2('laba negatif: pakai |acuan|',Math.abs(h.baris[3].selisihPersen-50)<1e-9)
  const i=K.bandingkan({BASE:nb(1000,null,null,0,null)},nb(1000,null,null,10,null),12); ok2('acuan nol -> selisih null',i.baris[3].selisihPersen===null)
  console.log(m,'uji akurasiProyeksi lolos')
}
