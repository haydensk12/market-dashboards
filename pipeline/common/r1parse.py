"""Generic STB R-1 parser: finds schedules by title text, maps (a)..(x) column letters, returns {line:{letter:value,'label':str}}."""
import openpyxl, os, re, glob, warnings
warnings.filterwarnings('ignore')
SCHED_RE = re.compile(r'^\s*(\d{3}[A-Z]?)\.\s+[A-Z]')

def files_for(path):
    if os.path.isdir(path):
        return sorted(glob.glob(os.path.join(path, '*.xls*')))
    return [path]

def iter_sheets(path):
    for f in files_for(path):
        try:
            wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
        except Exception as e:
            continue
        for ws in wb.worksheets:
            yield f, ws

def sheet_schedule(rows):
    for r in rows[:12]:
        for x in r:
            if isinstance(x, str):
                m = SCHED_RE.match(x.strip())
                if m:
                    return m.group(1), x.strip()
    return None, None

def parse(path, wanted):
    """wanted: set of schedule ids like {'210','410','755'}. returns {sched: {line: {...}}}"""
    out = {}
    for f, ws in iter_sheets(path):
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if not rows: continue
        sid, title = sheet_schedule(rows)
        if sid not in wanted:
            continue
        d = out.setdefault(sid, {})
        colmap = None
        for r in rows:
            letters = {}
            for j, x in enumerate(r):
                if isinstance(x, str) and re.fullmatch(r'\(([a-z]{1,2})\)', x.strip()):
                    letters[x.strip()[1:-1]] = j
            if len(letters) >= 2:
                colmap = letters; continue
            if colmap is None: continue
            # line number: an int in the first 3 cols that is repeated later in the row
            def asint(x):
                if isinstance(x, bool): return None
                if isinstance(x, (int, float)) and float(x).is_integer() and 0 < x < 1000: return int(x)
                if isinstance(x, str) and re.fullmatch(r'\d{1,3}', x.strip()): return int(x.strip())
                return None
            ln = None; lj = None
            for j in range(min(3, len(r))):
                v = asint(r[j])
                if v is not None and any(asint(y) == v for y in r[j+1:]):
                    ln = v; lj = j; break
            if ln is None: continue
            datacols = [j for L, j in colmap.items() if L != 'a']
            dmin = min(datacols) if datacols else len(r)
            label = ' '.join(str(x).strip() for j, x in enumerate(r) if lj < j < dmin and isinstance(x, str)
                             and x.strip() not in ('*', '') and not re.fullmatch(r'[\d-]+', x.strip())).strip()
            rec = {'label': label}
            for L, j in colmap.items():
                if j < len(r):
                    v = r[j]
                    if isinstance(v, str):
                        s = v.strip().replace(',', '')
                        if re.fullmatch(r'\(?-?\d+(\.\d+)?\)?', s):
                            v = float(s.strip('()')) * (-1 if s.startswith('(') else 1)
                    rec[L] = v
            if ln in d and d[ln].get('label'):
                continue  # keep first occurrence
            d[ln] = rec
    return out

def parse750(path):
    """Fuel schedule: returns {line: value} for lines 1-6 (gallons, cost $000)."""
    out = {}
    for f, ws in iter_sheets(path):
        rows = [list(r) for r in ws.iter_rows(values_only=True)]
        if not rows: continue
        txt = ' '.join(str(x) for r in rows[:25] for x in r if isinstance(x, str))
        if 'CONSUMPTION OF DIESEL FUEL' not in txt.upper(): continue
        for r in rows:
            for j in range(min(6, len(r))):
                x = r[j]
                if isinstance(x, (int, float)) and not isinstance(x, bool) and float(x).is_integer() and 1 <= x <= 6:
                    rest = r[j+1:]
                    if any(isinstance(y, (int, float)) and y == x for y in rest[-4:]):
                        nums = [y for y in rest if isinstance(y, (int, float)) and not isinstance(y, bool) and y != x]
                        if int(x) not in out:
                            out[int(x)] = nums[0] if nums else None
                    break
        if out: break
    return out
