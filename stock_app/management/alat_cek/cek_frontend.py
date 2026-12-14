"""Pemeriksa silang frontend <-> backend (tanpa Django/npm).
Pemakaian: python3 -I cek_frontend.py <folder_backend> <folder_frontend>
Memeriksa: (1) path endpoint di resources.ts & kode frontend ada di urls.py, (2) peta relasi form (RELASI/MULTI)
cocok dengan field relasi model, (3) interface types.ts bertag '// @serializer X' hanya memuat field yang ada di serializer,
(4) parameter filter yang dikirim frontend dikenal filterset/search backend.
"""
import contextlib
import io
import pathlib
import re
import runpy
import sys

BE, FE = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
sys.argv = ['cek_statis.py', str(BE)]
with contextlib.redirect_stdout(io.StringIO()):
    G = runpy.run_path(str(pathlib.Path(__file__).with_name('cek_statis.py')))
MODELS, SER, SER_MODEL, VIEW_MODEL, routes = G['MODELS'], G['SER'], G['SER_MODEL'], G['VIEW_MODEL'], G['routes']
merged, meta_info, deklarasi = G['merged'], G['meta_info'], G['deklarasi_serializer']

galat = []
ok = []
prefix = {p: vs for p, vs in routes}
src = {p.name: p.read_text() for p in (FE / 'src').rglob('*.ts*')}
semua = '\n'.join(src.values())

# 1) endpoint di resources.ts
res = src['resources.ts']
kunci = re.findall(r"kunci:\s*'([^']+)'", res)
for k in kunci:
    if k not in prefix:
        galat.append(f"resources.ts: endpoint '{k}' tidak ada di urls.py")
hilang = [p for p in prefix if p not in kunci]
for p in hilang:
    galat.append(f"urls.py: endpoint '{p}' belum ada di daftar Data Manual (resources.ts)")
ok.append(f"{len(kunci)} endpoint resources.ts vs {len(prefix)} route backend")

# path lain: /dashboard/, /banding/, /emiten/${kode}/<aksi>/
urls_src = (BE / 'urls.py').read_text()
for p in ['dashboard', 'banding']:
    if f"'{p}/'" not in urls_src and f'"{p}/"' not in urls_src:
        galat.append(f"urls.py: path '{p}/' tidak ditemukan")
views_src = (BE / 'views.py').read_text()
for aksi in set(re.findall(r"/emiten/\$\{kode\}/([a-z-]+)/", semua)):
    nama = aksi.replace('-', '_')
    if not re.search(rf"def {nama}\(", views_src):
        galat.append(f"frontend memanggil /emiten/<kode>/{aksi}/ tapi views.py tidak punya aksi '{nama}'")
    elif f"url_path='{aksi}'" not in views_src and aksi != nama:
        galat.append(f"aksi '{aksi}' (dengan tanda hubung) butuh url_path='{aksi}' di views.py")

# 2) RELASI / MULTI
rel_blok = re.search(r"export const RELASI[^{]*\{(.*?)\n\}\n", res, re.S).group(1)
multi = set(re.findall(r"'([a-z_]+)'", re.search(r"export const MULTI = new Set\(\[(.*?)\]\)", res, re.S).group(1)))
konstanta = {'KE_EMITEN': 'emiten', 'KE_LAPORAN': 'laporan-keuangan'}
dipakai_multi = set()
for m in re.finditer(r"^\s*'?([a-z-]+)'?:\s*\{(.*?)\},?\s*$", rel_blok, re.M):
    ep, isi = m.group(1), m.group(2)
    if ep not in prefix:
        galat.append(f"RELASI: endpoint '{ep}' tidak ada di urls.py")
        continue
    model = VIEW_MODEL.get(prefix[ep])
    rels = merged(model, 'rels') if model else {}
    for f, tgt in re.findall(r"([a-z_]+):\s*('[^']+'|[A-Z_]+)", isi):
        tgt = konstanta.get(tgt, tgt.strip("'"))
        if f not in rels:
            galat.append(f"RELASI[{ep}].{f}: bukan field relasi di model {model}")
            continue
        tmodel, kind, _ = rels[f]
        if tgt not in prefix or VIEW_MODEL.get(prefix[tgt]) != tmodel:
            galat.append(f"RELASI[{ep}].{f}: model tujuan {tmodel} tapi dipetakan ke endpoint '{tgt}'")
        if (kind == 'ManyToManyField') != (f in multi):
            galat.append(f"RELASI[{ep}].{f}: M2M={kind == 'ManyToManyField'} tapi di MULTI={f in multi}")
        dipakai_multi.add(f)
# FK/M2M model yang belum dipetakan (form tak punya dropdown)
for ep, vs in prefix.items():
    model = VIEW_MODEL.get(vs)
    if not model:
        continue
    for f in merged(model, 'rels'):
        if not re.search(rf"'?{re.escape(ep)}'?:\s*\{{[^}}]*\b{f}:", rel_blok):
            galat.append(f"RELASI: field relasi {model}.{f} (endpoint {ep}) belum dipetakan")

# 3) interface bertag @serializer
def field_serializer(cn):
    cls = SER[cn]
    model = SER_MODEL[cn]
    mi = meta_info(cls)
    cur = cls
    while (mi is None or 'fields' not in mi) and cur is not None:
        nxt = next((SER[b.id] for b in cur.bases if getattr(b, 'id', None) in SER), None)
        cur = nxt
        mi = meta_info(cur) if cur else None
    f = set(deklarasi(cls))
    fl = (mi or {}).get('fields')
    if isinstance(fl, list):
        f |= set(fl)
    else:  # '__all__'
        f |= merged(model, 'fields') | set(merged(model, 'rels')) | {'id'}
    return f

n_tipe = n_prop = 0
for m in re.finditer(r"export interface (\w+) \{\s*\n\s*// @serializer (\w+)\n(.*?)\n\}", src['types.ts'], re.S):
    nama, sn, badan = m.groups()
    n_tipe += 1
    if sn not in SER_MODEL:
        galat.append(f"types.ts {nama}: serializer '{sn}' tidak ada")
        continue
    ada = field_serializer(sn)
    for p in re.findall(r"^\s*([A-Za-z_0-9]+)\??:", badan, re.M):
        n_prop += 1
        if p not in ada:
            galat.append(f"types.ts {nama}.{p}: tidak ada di serializer {sn}")

# 4) parameter query
filt = (BE / 'filters.py').read_text()
for p in ['emiten_kode', 'kelompok_usaha']:
    if p not in filt:
        galat.append(f"filters.py: tidak ada filter '{p}' yang dipakai frontend")
if "search_fields" not in views_src:
    galat.append("views.py: tidak ada search_fields (frontend memakai ?search=)")
bd = re.search(r"def banding.*?(?=\n    def |\nclass |\Z)", views_src, re.S)
ban = bd.group(0) if bd else views_src
for p in ['emiten', 'kelompok_usaha', 'tahun', 'periode']:
    if f"'{p}'" not in ban and f'"{p}"' not in ban:
        galat.append(f"views.py banding: parameter '{p}' tidak dibaca")

print(f"OK: {'; '.join(ok)}; {n_tipe} interface / {n_prop} properti dicocokkan dengan serializer")
print(f"\nGALAT ({len(galat)}):")
for g in galat:
    print('  -', g)
