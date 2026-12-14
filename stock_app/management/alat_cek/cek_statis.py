"""Pemeriksa statis konsistensi models / serializers / filters / views / urls / services (tanpa Django).
Pemakaian: python3 -I cek_statis.py <folder>
Memeriksa nama field, relasi (select/prefetch/filter), source= serializer, aturan Meta.fields DRF,
dan kelengkapan model -> serializer -> viewset -> route.
"""
import ast
import pathlib
import re
import sys

D = pathlib.Path(sys.argv[1])
SRC = {n: (D / f'{n}.py').read_text() for n in ['models', 'serializers', 'filters', 'views', 'urls', 'services']}
TREE = {n: ast.parse(s) for n, s in SRC.items()}
GALAT, INFO = [], []


def err(file, line, msg):
    GALAT.append(f"{file}.py:{line}  {msg}")


# ------------------------------------------------------------------ MODELS
FIELD_CALLS = {
    'CharField', 'TextField', 'IntegerField', 'DecimalField', 'DateField', 'DateTimeField', 'BooleanField',
    'URLField', 'ImageField', 'BigIntegerField', 'PositiveSmallIntegerField', 'PositiveIntegerField',
    'JSONField', 'GeneratedField', 'FloatField', 'EmailField', 'SlugField', 'FileField', 'AutoField',
}
REL_CALLS = {'ForeignKey', 'OneToOneField', 'ManyToManyField'}
HELPER_FIELDS = {'_uang', '_rasio_field'}
LOOKUPS = {'exact', 'iexact', 'contains', 'icontains', 'gt', 'gte', 'lt', 'lte', 'in', 'isnull', 'startswith',
           'istartswith', 'endswith', 'range', 'year', 'month', 'day', 'date'}


class M:
    def __init__(self, name, bases, abstract, line):
        self.name, self.bases, self.abstract, self.line = name, bases, abstract, line
        self.fields, self.rels, self.props, self.reverse = set(), {}, set(), {}


MODELS = {}
for node in TREE['models'].body:
    if not isinstance(node, ast.ClassDef):
        continue
    bases = [b.id if isinstance(b, ast.Name) else getattr(b, 'attr', '') for b in node.body and node.bases]
    abstract = False
    for b in node.body:
        if isinstance(b, ast.ClassDef) and b.name == 'Meta':
            for s in b.body:
                if isinstance(s, ast.Assign) and getattr(s.targets[0], 'id', '') == 'abstract':
                    abstract = bool(getattr(s.value, 'value', False))
    m = M(node.name, bases, abstract, node.lineno)
    for b in node.body:
        if isinstance(b, ast.FunctionDef):
            m.props.add(b.name)
        elif isinstance(b, ast.ClassDef):
            m.props.add(b.name)
        elif isinstance(b, ast.Assign) and len(b.targets) == 1 and isinstance(b.targets[0], ast.Name):
            nm, val = b.targets[0].id, b.value
            func = None
            if isinstance(val, ast.Call):
                f = val.func
                func = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', None)
            if func in REL_CALLS:
                tgt = None
                if val.args:
                    a = val.args[0]
                    tgt = a.id if isinstance(a, ast.Name) else getattr(a, 'value', None)
                rn = next((k.value.value for k in val.keywords if k.arg == 'related_name'), None)
                m.rels[nm] = (tgt, func, rn)
            elif func in FIELD_CALLS or func in HELPER_FIELDS:
                m.fields.add(nm)
            else:
                m.props.add(nm)
    MODELS[node.name] = m

# hanya class turunan Model (langsung/tak langsung)
def is_model(n, seen=()):
    if n in ('Model',):
        return True
    m = MODELS.get(n)
    return bool(m) and any(is_model(b) for b in m.bases if b not in seen)


MODELS = {k: v for k, v in MODELS.items() if is_model(k) or any(b == 'Model' for b in v.bases)}


def merged(name, attr, seen=None):
    seen = seen or set()
    if name in seen or name not in MODELS:
        return type(getattr(MODELS[name], attr))() if name in MODELS else set()
    seen.add(name)
    m = MODELS[name]
    base = getattr(m, attr)
    out = dict(base) if isinstance(base, dict) else set(base)
    for b in m.bases:
        if b in MODELS:
            sub = merged(b, attr, seen)
            if isinstance(out, dict):
                for k, v in sub.items():
                    out.setdefault(k, v)
            else:
                out |= sub
    return out


for n, m in MODELS.items():
    m.all_fields, m.all_rels, m.all_props = merged(n, 'fields'), merged(n, 'rels'), merged(n, 'props')

# relasi balik
for n, m in MODELS.items():
    if m.abstract:
        continue
    for fn, (tgt, kind, rn) in m.all_rels.items():
        if tgt in MODELS:
            nama = rn or (n.lower() if kind == 'OneToOneField' else n.lower() + '_set')
            MODELS[tgt].reverse[nama] = (n, kind)

CONCRETE = {n for n, m in MODELS.items() if not m.abstract}


def resolve(model, path, boleh_prop=True):
    """Telusuri path (a__b__c atau a.b.c). Return None bila valid, else pesan galat."""
    segs = path.replace('.', '__').split('__')
    cur = model
    for i, s in enumerate(segs):
        last = i == len(segs) - 1
        if cur is None:   # sudah mencapai field biasa; sisanya harus lookup
            if all(x in LOOKUPS for x in segs[i:]):
                return None
            return f"segmen '{s}' setelah field biasa"
        m = MODELS[cur]
        if s in LOOKUPS and i > 0 and all(x in LOOKUPS for x in segs[i:]):
            return None
        if s.endswith('_id') and s[:-3] in m.all_rels:
            cur = None
        elif s in ('pk', 'id'):
            cur = None
        elif s in m.all_rels:
            tgt = m.all_rels[s][0]
            cur = tgt if tgt in MODELS else '__ext__'
            if cur == '__ext__':
                return None
        elif s in m.reverse:
            cur = m.reverse[s][0]
        elif s in m.all_fields:
            cur = None
        elif s in m.all_props:
            if not boleh_prop:
                return f"'{s}' bukan field (hanya property/method)"
            if not last:
                return f"'{s}' adalah property; tidak bisa ditelusuri lebih jauh"
            return None
        elif s.startswith('get_') and s.endswith('_display') and s[4:-8] in m.all_fields:
            return None
        else:
            return f"'{s}' tidak ada pada {model}"
    return None


def resolve_relasi(model, path):
    """Untuk select_related/prefetch_related: setiap segmen harus relasi (forward atau reverse)."""
    cur = model
    for s in path.split('__'):
        m = MODELS.get(cur)
        if not m:
            return None
        if s in m.all_rels:
            cur = m.all_rels[s][0]
        elif s in m.reverse:
            cur = m.reverse[s][0]
        else:
            return f"'{s}' bukan relasi pada {cur}"
    return None


# ------------------------------------------------------------------ SERIALIZERS / FILTERS
def kw(call, nama):
    for k in call.keywords:
        if k.arg == nama:
            return k.value
    return None


def const_list(node):
    if isinstance(node, (ast.List, ast.Tuple)):
        return [e.value for e in node.elts if isinstance(e, ast.Constant)]
    if isinstance(node, ast.Constant):
        return node.value
    return None


def kelas(treename):
    return {n.name: n for n in TREE[treename].body if isinstance(n, ast.ClassDef)}


def meta_info(cls):
    for b in cls.body:
        if isinstance(b, ast.ClassDef) and b.name == 'Meta':
            info = {}
            for s in b.body:
                if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name):
                    t = s.targets[0].id
                    if t == 'model':
                        info['model'] = s.value.id if isinstance(s.value, ast.Name) else None
                    elif t in ('fields', 'read_only_fields', 'exclude'):
                        info[t] = const_list(s.value)
                        if isinstance(s.value, ast.Dict):
                            info[t] = [k.value for k in s.value.keys if isinstance(k, ast.Constant)]
            for bb in b.bases if hasattr(b, 'bases') else []:
                pass
            info['_bases'] = [getattr(bb, 'value', None) and getattr(bb.value, 'id', None) for bb in b.bases]
            return info
    return None


SER = kelas('serializers')
FIL = kelas('filters')
VIEWS = kelas('views')

# ---- serializer
HELPER_SRC = {'display': lambda c: f"get_{c.args[0].value}_display"}


def deklarasi_serializer(cls, cache={}):
    """Field yang dideklarasikan: {nama: (source|None, jenis, line)} termasuk warisan dari serializer di file."""
    if cls.name in cache:
        return cache[cls.name]
    out = {}
    for b in cls.bases:
        bn = b.id if isinstance(b, ast.Name) else None
        if bn in SER:
            out.update(deklarasi_serializer(SER[bn]))
    for s in cls.body:
        if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name) and isinstance(s.value, ast.Call):
            nm, call = s.targets[0].id, s.value
            f = call.func
            fname = f.attr if isinstance(f, ast.Attribute) else getattr(f, 'id', '')
            src = kw(call, 'source')
            src = src.value if isinstance(src, ast.Constant) else None
            if fname == 'display' and call.args:
                src = f"get_{call.args[0].value}_display"
            if fname == 'desimal':
                src = None
            out[nm] = (src, fname, s.lineno)
    cache[cls.name] = out
    return out


def model_serializer(cls):
    mi = meta_info(cls)
    if mi and mi.get('model'):
        return mi['model'], mi
    for b in cls.bases:
        bn = b.id if isinstance(b, ast.Name) else None
        if bn in SER:
            r = model_serializer(SER[bn])
            if r[0]:
                return r
    return None, mi


SER_MODEL = {}
for cn, cls in SER.items():
    model, mi = model_serializer(cls)
    if not model:
        continue
    SER_MODEL[cn] = model
    if model not in MODELS:
        err('serializers', cls.lineno, f"{cn}: Meta.model '{model}' tidak ada di models.py")
        continue
    decl = deklarasi_serializer(cls)
    meths = {n.name for n in ast.walk(cls) if isinstance(n, ast.FunctionDef)}
    # method field
    for nm, (src, fname, line) in decl.items():
        if fname == 'SerializerMethodField' and f"get_{nm}" not in meths:
            # boleh didefinisikan di parent
            tertemu = False
            for b in cls.bases:
                bn = b.id if isinstance(b, ast.Name) else None
                if bn in SER and any(isinstance(n, ast.FunctionDef) and n.name == f"get_{nm}" for n in ast.walk(SER[bn])):
                    tertemu = True
            if not tertemu:
                err('serializers', line, f"{cn}.{nm}: SerializerMethodField tanpa method get_{nm}")
        if src and src != '__str__' and src != '*':
            r = resolve(model, src)
            if r:
                err('serializers', line, f"{cn}.{nm} source='{src}': {r}")
    # aturan DRF: field deklarasi harus ada di Meta.fields (bila berupa list)
    if mi:
        fl = mi.get('fields')
        if isinstance(fl, list):
            for nm in decl:
                if nm not in fl:
                    err('serializers', decl[nm][2], f"{cn}: field '{nm}' dideklarasikan tapi tidak ada di Meta.fields")
            for nm in fl:
                if nm not in decl and resolve(model, nm):
                    err('serializers', cls.lineno, f"{cn}: Meta.fields memuat '{nm}' yang tidak ada")
        for nm in (mi.get('read_only_fields') or []):
            if resolve(model, nm, boleh_prop=False) and nm not in decl:
                err('serializers', cls.lineno, f"{cn}: read_only_fields '{nm}' bukan field model")
    # 'fields' tidak diset & tidak exclude -> DRF assertion
    if mi is not None and 'fields' not in mi and 'exclude' not in mi:
        err('serializers', cls.lineno, f"{cn}: Meta tanpa 'fields' atau 'exclude' (DRF akan error)")

# ---- filters
def deklarasi_filter(cls):
    out = {}
    for b in cls.bases:
        bn = b.id if isinstance(b, ast.Name) else None
        if bn in FIL:
            out.update(deklarasi_filter(FIL[bn]))
    for s in cls.body:
        if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name) and isinstance(s.value, ast.Call):
            call = s.value
            fn = call.func.attr if isinstance(call.func, ast.Attribute) else ''
            if fn.endswith('Filter'):
                fld = kw(call, 'field_name')
                meth = kw(call, 'method')
                out[s.targets[0].id] = (fld.value if isinstance(fld, ast.Constant) else None,
                                        meth.value if isinstance(meth, ast.Constant) else None, s.lineno)
    return out


def model_filter(cls):
    mi = meta_info(cls)
    if mi and mi.get('model'):
        return mi['model'], mi
    for b in cls.bases:
        bn = b.id if isinstance(b, ast.Name) else None
        if bn in FIL:
            r = model_filter(FIL[bn])
            if r[0]:
                return r[0], mi or r[1]
    return None, mi


FIL_MODEL = {}
for cn, cls in FIL.items():
    model, mi = model_filter(cls)
    if not model:
        continue
    FIL_MODEL[cn] = model
    if model not in MODELS:
        err('filters', cls.lineno, f"{cn}: Meta.model '{model}' tidak ada")
        continue
    meths = {n.name for n in ast.walk(cls) if isinstance(n, ast.FunctionDef)}
    for nm, (fld, meth, line) in deklarasi_filter(cls).items():
        if fld:
            r = resolve(model, fld, boleh_prop=False)
            if r:
                err('filters', line, f"{cn}.{nm} field_name='{fld}': {r}")
        if meth and meth not in meths:
            err('filters', line, f"{cn}.{nm}: method '{meth}' tidak ditemukan")
    for nm in (mi.get('fields') or []) if mi else []:
        if isinstance(nm, str) and resolve(model, nm, boleh_prop=False):
            err('filters', cls.lineno, f"{cn}: Meta.fields '{nm}' tidak ada pada {model}")

# ---- chain queryset checker (semua file)
CHAIN_PATH_FUNCS = {'filter', 'exclude', 'get', 'order_by', 'values', 'values_list', 'select_related', 'prefetch_related',
                    'aggregate'}


def chain_root(call):
    """Kembalikan (ModelName, [method calls urut]) bila call berawal Model.objects.<...>."""
    calls = []
    node = call
    while isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        calls.append(node)
        node = node.func.value
    if isinstance(node, ast.Attribute) and node.attr == 'objects' and isinstance(node.value, ast.Name):
        if node.value.id in MODELS:
            return node.value.id, list(reversed(calls))
    return None, None


def cek_chain(fname, node):
    model, calls = chain_root(node)
    if not model:
        return
    anot = set()
    for c in calls:
        meth = c.func.attr
        if meth == 'annotate':
            anot |= {k.arg for k in c.keywords if k.arg}
        if meth in ('select_related', 'prefetch_related'):
            for a in c.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    r = resolve_relasi(model, a.value)
                    if r:
                        err(fname, c.lineno, f"{model}.{meth}('{a.value}'): {r}")
        elif meth in ('filter', 'exclude', 'get', 'create', 'update_or_create', 'get_or_create'):
            for k in c.keywords:
                if k.arg and meth in ('filter', 'exclude', 'get') and k.arg.split('__')[0] not in anot:
                    r = resolve(model, k.arg, boleh_prop=False)
                    if r:
                        err(fname, c.lineno, f"{model}.{meth}({k.arg}=…): {r}")
        elif meth in ('order_by', 'values', 'values_list'):
            for a in c.args:
                if isinstance(a, ast.Constant) and isinstance(a.value, str):
                    p = a.value.lstrip('-')
                    if p.split('__')[0] in anot or p == '?':
                        continue
                    r = resolve(model, p, boleh_prop=False)
                    if r:
                        err(fname, c.lineno, f"{model}.{meth}('{a.value}'): {r}")


for fname in ('views', 'serializers', 'filters', 'services', 'models'):
    for node in ast.walk(TREE[fname]):
        if isinstance(node, ast.Call):
            cek_chain(fname, node)

# ---- views
IMPORT_SER = {a.name for n in TREE['views'].body if isinstance(n, ast.ImportFrom) and n.module == 'serializers' for a in n.names}
IMPORT_MOD = {a.name for n in TREE['views'].body if isinstance(n, ast.ImportFrom) and n.module == 'models' for a in n.names}
for n in IMPORT_SER - set(SER) - {n.name for n in TREE['serializers'].body if isinstance(n, ast.FunctionDef)}:
    err('views', 1, f"impor serializers.{n} tidak ada")
for n in IMPORT_MOD - set(MODELS):
    err('views', 1, f"impor models.{n} tidak ada")

VIEW_MODEL = {}
for cn, cls in VIEWS.items():
    qs_model, ser, filt = None, None, None
    for s in cls.body:
        if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name):
            t = s.targets[0].id
            if t == 'queryset' and isinstance(s.value, ast.Call | ast.Attribute):
                node = s.value
                m, _ = chain_root(node) if isinstance(node, ast.Call) else (None, None)
                if not m and isinstance(node, ast.Attribute) and node.attr == 'objects':
                    m = node.value.id if isinstance(node.value, ast.Name) else None
                qs_model = m
            elif t == 'serializer_class':
                ser = s.value.id if isinstance(s.value, ast.Name) else None
            elif t == 'filterset_class':
                filt = s.value.attr if isinstance(s.value, ast.Attribute) else None
            elif t in ('search_fields', 'ordering_fields', 'filterset_fields') and qs_model:
                for nm in const_list(s.value) or []:
                    p = nm.lstrip('^=@$-')
                    r = resolve(qs_model, p, boleh_prop=False)
                    if r:
                        err('views', s.lineno, f"{cn}.{t} '{nm}': {r}")
            elif t == 'lookup_field' and qs_model:
                r = resolve(qs_model, s.value.value, boleh_prop=False)
                if r:
                    err('views', s.lineno, f"{cn}.lookup_field: {r}")
    if not qs_model:
        for mt in re.finditer(r'\b([A-Z]\w+)\.objects', ast.get_source_segment(SRC['views'], cls) or ''):
            if mt.group(1) in MODELS:
                qs_model = mt.group(1)
                break
        if not qs_model and 'watchlist_queryset' in (ast.get_source_segment(SRC['views'], cls) or ''):
            qs_model = 'WatchlistSaham'
    if qs_model:
        VIEW_MODEL[cn] = qs_model
        if ser and ser in SER_MODEL and SER_MODEL[ser] != qs_model:
            err('views', cls.lineno, f"{cn}: serializer {ser} untuk {SER_MODEL[ser]} tapi queryset {qs_model}")
        if filt:
            if filt not in FIL:
                err('views', cls.lineno, f"{cn}: filterset_class f.{filt} tidak ada di filters.py")
            elif FIL_MODEL.get(filt) != qs_model:
                err('views', cls.lineno, f"{cn}: filter {filt} untuk {FIL_MODEL.get(filt)} tapi queryset {qs_model}")
    # get_serializer_class: semua nama Serializer yang dipakai harus ada
    for n in ast.walk(cls):
        if isinstance(n, ast.Name) and n.id.endswith('Serializer') and n.id not in SER and n.id not in IMPORT_SER:
            err('views', n.lineno, f"{cn}: nama {n.id} tidak diimpor/ada")

# f.xxx di views
import re
for mt in re.finditer(r'\bf\.(\w+)', SRC['views']):
    nama = mt.group(1)
    if nama not in FIL and nama not in {n.name for n in TREE['filters'].body if isinstance(n, ast.FunctionDef)}:
        err('views', SRC['views'][:mt.start()].count('\n') + 1, f"f.{nama} tidak ada di filters.py")

# ---- urls
routes = re.findall(r"router\.register\('([^']+)',\s*v\.(\w+)", SRC['urls'])
for pfx, vs in routes:
    if vs not in VIEWS:
        err('urls', 1, f"route '{pfx}' -> v.{vs} tidak ada di views.py")
for mt in re.finditer(r'\bv\.(\w+)', SRC['urls']):
    if mt.group(1) not in VIEWS:
        err('urls', 1, f"v.{mt.group(1)} tidak ada di views.py")

# ---- kelengkapan
dilayani_ser = set(SER_MODEL.values())
dilayani_view = set(VIEW_MODEL.values())
dilayani_route = {VIEW_MODEL.get(vs) for _, vs in routes}
for n in sorted(CONCRETE):
    kurang = []
    if n not in dilayani_ser:
        kurang.append('serializer')
    if n not in dilayani_view:
        kurang.append('viewset')
    if n not in dilayani_route:
        kurang.append('route')
    if kurang:
        INFO.append(f"model {n}: belum ada {', '.join(kurang)}")

# ---- impor serializers dari models
for n in TREE['serializers'].body:
    if isinstance(n, ast.ImportFrom) and n.module == 'models':
        for a in n.names:
            if a.name not in MODELS:
                err('serializers', n.lineno, f"impor models.{a.name} tidak ada")

print(f"Model konkret: {len(CONCRETE)} | serializer: {len(SER_MODEL)} | filterset: {len(FIL_MODEL)} | viewset: {len(VIEW_MODEL)} | route: {len(routes)}")
print(f"\nGALAT ({len(GALAT)}):")
for g in GALAT:
    print("  -", g)
print(f"\nKELENGKAPAN ({len(INFO)}):")
for i in INFO:
    print("  -", i)