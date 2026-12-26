"""最小 PDF 文本抽取器：解析交叉引用表、页面树、内容流与 ToUnicode CMap。
只用于本项目的对比，不追求通用性。
"""
import re
import sys
import zlib


def load_objects(data):
    objs = {}
    for m in re.finditer(rb"(\d+)\s+0\s+obj\b", data):
        num = int(m.group(1))
        start = m.end()
        end = data.find(b"endobj", start)
        if end < 0:
            continue
        objs[num] = data[start:end]
    return objs


def stream_bytes(obj):
    i = obj.find(b"stream")
    if i < 0:
        return b""
    j = i + 6
    if obj[j:j + 2] == b"\r\n":
        j += 2
    elif obj[j:j + 1] == b"\n":
        j += 1
    k = obj.rfind(b"endstream")
    raw = obj[j:k]
    try:
        return zlib.decompress(raw)
    except Exception:
        return raw


def parse_cmap(txt):
    """返回 {code: unicode_str}"""
    mapping = {}
    for blk in re.findall(rb"beginbfchar(.*?)endbfchar", txt, re.S):
        for src, dst in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
            code = int(src, 16)
            try:
                mapping[code] = bytes.fromhex(dst.decode()).decode("utf-16-be", "ignore")
            except Exception:
                pass
    for blk in re.findall(rb"beginbfrange(.*?)endbfrange", txt, re.S):
        for m in re.finditer(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*(<([0-9A-Fa-f]+)>|\[(.*?)\])", blk, re.S):
            lo, hi = int(m.group(1), 16), int(m.group(2), 16)
            if m.group(4):
                base = bytes.fromhex(m.group(4).decode())
                try:
                    start = int.from_bytes(base, "big")
                except Exception:
                    continue
                for k in range(lo, hi + 1):
                    v = (start + (k - lo)).to_bytes(len(base), "big")
                    mapping[k] = v.decode("utf-16-be", "ignore")
            elif m.group(5):
                items = re.findall(rb"<([0-9A-Fa-f]+)>", m.group(5))
                for idx, it in enumerate(items):
                    try:
                        mapping[lo + idx] = bytes.fromhex(it.decode()).decode("utf-16-be", "ignore")
                    except Exception:
                        pass
    return mapping


def get_ref(obj, key):
    m = re.search(key + rb"\s+(\d+)\s+0\s+R", obj)
    return int(m.group(1)) if m else None


def page_children(objs):
    """返回按阅读顺序的页面对象号列表"""
    root = None
    for num, obj in objs.items():
        if b"/Type /Catalog" in obj or b"/Type/Catalog" in obj:
            root = num
            break
    if root is None:
        return sorted(objs)
    pages_ref = get_ref(objs[root], rb"/Pages")
    order = []

    def walk(num, depth=0):
        if depth > 20:
            return
        obj = objs.get(num, b"")
        kids = re.search(rb"/Kids\s*\[(.*?)\]", obj, re.S)
        if kids:
            for ref in re.findall(rb"(\d+)\s+0\s+R", kids.group(1)):
                walk(int(ref), depth + 1)
        elif b"/Type /Page" in obj or b"/Type/Page" in obj:
            order.append(num)

    walk(pages_ref)
    return order


def font_maps(objs, page_obj):
    """页面资源中的字体 -> {资源名: cmap}"""
    res = page_obj
    m = re.search(rb"/Resources\s+(\d+)\s+0\s+R", page_obj)
    if m:
        res = objs.get(int(m.group(1)), page_obj)
    fonts = {}
    fm = re.search(rb"/Font\s*<<(.*?)>>", res, re.S)
    if fm:
        block = fm.group(1)
        for name, ref in re.findall(rb"/([A-Za-z0-9+#-]+)\s+(\d+)\s+0\s+R", block):
            fobj = objs.get(int(ref), b"")
            tu = get_ref(fobj, rb"/ToUnicode")
            if tu and tu in objs:
                fonts[name.decode()] = parse_cmap(stream_bytes(objs[tu]))
    return fonts


def decode_text(content, fonts):
    out = []
    cur = None
    i = 0
    n = len(content)
    # 依次扫描指令
    token_re = re.compile(rb"/([A-Za-z0-9+#-]+)\s+[\d.]+\s+Tf|\[(.*?)\]\s*TJ|\((.*?)\)\s*Tj|<([0-9A-Fa-f\s]+)>\s*Tj|(T\*|Td|TD|Tm|BT|ET)", re.S)
    for m in token_re.finditer(content):
        if m.group(1):
            cur = fonts.get(m.group(1).decode())
        elif m.group(2) is not None:
            for hx in re.findall(rb"<([0-9A-Fa-f\s]+)>", m.group(2)):
                out.append(dec_hex(hx, cur))
        elif m.group(3) is not None:
            s = m.group(3)
            if cur:
                out.append("".join(cur.get(b, "") for b in s))
            else:
                out.append(s.decode("latin-1", "ignore"))
        elif m.group(4) is not None:
            out.append(dec_hex(m.group(4), cur))
        elif m.group(5):
            out.append("\n")
    return "".join(out)


def dec_hex(hx, cmap):
    hx = re.sub(rb"\s+", b"", hx)
    if len(hx) % 2:
        hx += b"0"
    raw = bytes.fromhex(hx.decode())
    if not cmap:
        return ""
    res = []
    if max(cmap.keys(), default=0) > 255:
        for i in range(0, len(raw) - 1, 2):
            code = int.from_bytes(raw[i:i + 2], "big")
            res.append(cmap.get(code, ""))
    else:
        for b in raw:
            res.append(cmap.get(b, ""))
    return "".join(res)


def extract(path):
    data = open(path, "rb").read()
    objs = load_objects(data)
    pages = []
    for num in page_children(objs):
        obj = objs[num]
        fonts = font_maps(objs, obj)
        # 内容流
        c = re.search(rb"/Contents\s*(\[.*?\]|\d+\s+0\s+R)", obj, re.S)
        content = b""
        if c:
            spec = c.group(1)
            refs = [int(x) for x in re.findall(rb"(\d+)\s+0\s+R", spec)]
            for r in refs:
                content += stream_bytes(objs.get(r, b"")) + b"\n"
        txt = decode_text(content, fonts)
        txt = re.sub(r"\n{2,}", "\n", txt)
        pages.append(txt.strip())
    return pages


if __name__ == "__main__":
    pages = extract(sys.argv[1])
    print("pages:", len(pages))
    for i, p in enumerate(pages[:3], 1):
        print(f"--- p{i} ---")
        print(p[:400])
