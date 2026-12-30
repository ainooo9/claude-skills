#!/usr/bin/env python3
"""检查商品目录、校验静态网页、打包或在本机预览。Python 3.9+，只用标准库。

  python3 site_tools.py catalog catalog.json
  python3 site_tools.py check dist
  python3 site_tools.py pack dist demo.zip
  python3 site_tools.py preview dist --minutes 15
  python3 site_tools.py selftest

catalog 读取 UTF-8 JSON 数组，每个规格一行。图片路径相对 JSON，示例
[{"name":"示例","sku":"A","currency":"USD","priceMinor":299,"stock":1,
  "canBuy":true,"image":"demo.png","alt":"产品正面"}]
也支持含 currency 和 products 的对象，商品可含带 sku、label 的 variants。
缺价、缺货或缺少购买许可时只做展示。价格单位为最小货币单位。

网页需是可信、独立、只含公开文件的静态目录，含 index.html，限 128 MiB。
打包和预览包含该目录中所有允许的文件。先用 check 查看清单并核准内容。
只检查常用 HTML、CSS 引用。无法识别动态加载，不能代替浏览器和隐私检查。
预览读取启动时的快照，改动后须重启。预览对网页设置同源资源和表单限制。
"""
import argparse
import http.client
import json
import mimetypes
import re
import stat
import sys
import tempfile
import threading
import time
import unicodedata
import zipfile
from html.parser import HTMLParser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

IMAGES = set("jpg jpeg png gif webp svg avif ico".split())
TYPES = IMAGES | set("html htm css js mjs json woff woff2 ttf otf mp4 webm mp3 wav vtt glb gltf bin".split())
LIMIT = 128 * 1024**2
MAX_INT = 2**53 - 1


def need(ok, message):
    if not ok:
        raise ValueError(message)


def safe_name(part):
    need(part and not part.startswith(".") and part == part.strip().rstrip(".")
         and not re.search(r'[\x00-\x1f<>:"/\\|?*#%]', part)
         and not re.match(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\.|$)", part)
         and part.casefold() not in {"node_modules", "package.json", "package-lock.json", "__pycache__"},
         f"不可移植或非公开的文件名 {part!r}")


def inspect_file(path, folder=False):
    mode = path.lstat()
    need(not (getattr(mode, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT),
         f"不接受重解析点 {path.name}")
    need(stat.S_ISDIR(mode.st_mode) if folder else stat.S_ISREG(mode.st_mode),
         f"文件类型错误或为链接 {path.name}")
    return mode.st_size


def unique(pairs):
    obj = dict(pairs)
    need(len(obj) == len(pairs), "JSON 字段重复")
    return obj


def invalid(_):
    raise ValueError("JSON 数字无效")


def catalog(path):
    need(0 < inspect_file(path) <= 8 * 1024**2, "商品目录应在 8 MiB 以内且非空")
    data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique,
                      parse_constant=invalid)
    root = {"products": data} if isinstance(data, list) else data
    need(isinstance(root, dict) and isinstance(root.get("products"), list) and root["products"],
         "需要非空数组或含 products 的目录")
    skus, ids = set(), set()
    available = 0

    def field(obj, key, tag, seen=None):
        value = obj.get(key)
        need(type(value) is str and value and value == value.strip(), f"{tag} 需要有效的 {key}")
        if seen is not None:
            need(value not in seen, f"{tag} 重复的 {key}")
            seen.add(value)
        return value

    def flag(obj, default, tag):
        value = obj.get("canBuy", default)
        need(type(value) is bool, f"{tag} canBuy 应为布尔值")
        return value

    shop = flag(root, True, "目录")
    for i, item in enumerate(root["products"], 1):
        tag = f"商品 {i}"
        need(isinstance(item, dict), f"{tag} 应为对象")
        field(item, "name", tag)
        if "id" in item:
            field(item, "id", tag, ids)
        product = flag(item, True, tag)
        rows = item.get("variants", [item])
        need(isinstance(rows, list) and rows, f"{tag} 缺规格")
        labels = set()
        for j, row in enumerate(rows, 1):
            at = f"{tag} 规格 {j}"
            need(isinstance(row, dict), f"{at} 应为对象")
            field(row, "sku", at, skus)
            if "variants" in item:
                field(row, "label", at, labels)
            merged = {**item, **row}
            currency = merged.get("currency", root.get("currency"))
            need(isinstance(currency, str) and re.fullmatch("[A-Z]{3}", currency)
                 and root.get("currency", currency) == item.get("currency", currency) == currency,
                 f"{at} 币种缺失或冲突")
            parts = field(merged, "image", at).removeprefix("./").split("/")
            image = path.parent
            for part in parts[:-1]:
                safe_name(part)
                image /= part
                inspect_file(image, folder=True)
            safe_name(parts[-1])
            image /= parts[-1]
            need(image.suffix[1:].lower() in IMAGES and inspect_file(image) > 0,
                 f"{at} 需要本地图片")
            field(merged, "alt", at)
            selling = flag(row, False, at) and product and shop
            for key in ("priceMinor", "stock"):
                n = row.get(key)
                need((not selling and n is None) or
                     (type(n) is int and int(selling) <= n <= MAX_INT), f"{at} 无效的 {key}")
            available += selling
    return {"products": len(root["products"]), "skus": len(skus), "buyable": available}


def nfc(s):
    return unicodedata.normalize("NFC", s)


def snapshot(folder):
    inspect_file(folder, folder=True)
    root = folder.resolve(strict=True)
    need(root not in (Path(root.anchor), Path.home().resolve()), "请选择独立成品目录")
    files, seen, physical = {}, set(), set()
    remaining = LIMIT
    pending = [(root, "")]
    while pending:
        parent, prefix = pending.pop()
        for path in sorted(parent.iterdir()):
            if (path.name.casefold() in {".ds_store", "thumbs.db", "desktop.ini"}
                    and stat.S_ISREG(path.lstat().st_mode)):
                continue
            name = nfc(path.name)
            safe_name(name)
            key = prefix + name
            need(key.casefold() not in seen and len(seen) < 5000, f"文件名冲突或文件过多 {key}")
            seen.add(key.casefold())
            info = path.lstat()
            identity = (info.st_dev, info.st_ino)
            if info.st_ino:
                need(identity not in physical, f"目录中多个路径对应同一文件 {key}")
                physical.add(identity)
            if stat.S_ISDIR(info.st_mode):
                inspect_file(path, folder=True)
                pending.append((path, key + "/"))
                continue
            need(path.suffix[1:].lower() in TYPES, f"请先移出非静态资源 {key}")
            size = inspect_file(path)
            need(0 < size <= remaining, f"空文件或超过 128 MiB 限额 {key}")
            with path.open("rb") as stream:
                files[key] = stream.read(size + 1)
            need(len(files[key]) == size, f"读取时文件发生改变 {key}")
            remaining -= size
    need("index.html" in files, "站点缺少 index.html")
    return files


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.meta, self.links = set(), set(), []
        self.current = ""

    def css(self, text):
        text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
        refs = r"""url\(\s*(?:"([^"]*)"|'([^']*)'|([^'")]*))\s*\)|@import\s+["']([^"']+)["']"""
        for m in re.finditer(refs, text, re.I):
            self.links.append((next(v for v in m.groups() if v is not None).strip(), False))

    def handle_starttag(self, tag, attrs):
        self.current = tag
        a = {k: (v or "").strip() for k, v in attrs}
        if tag == "html" and a.get("lang"):
            self.meta.add("lang")
        if tag == "meta" and a.get("name", "").lower() == "viewport" and a.get("content"):
            self.meta.add("viewport")
        need(tag != "base", "不支持 base 标签")
        need(tag != "img" or "alt" in a, "图片缺少 alt")
        if a.get("id"):
            need(a["id"] not in self.ids, "id 重复")
            self.ids.add(a["id"])
        keys = ("src", "href", "poster", "action", "formaction", "xlink:href")
        for key in (keys + ("data",) if tag == "object" else keys):
            if key in a:
                need(a[key] or key != "src", "空 src")
                self.links.append((a[key], tag == "a" and key == "href"))
        for src in re.finditer(r"(?:^|,)\s*(data:\S+|[^,\s]+)[^,]*", a.get("srcset", ""), re.I):
            self.links.append((src[1], False))
        self.css(a.get("style", ""))

    def handle_data(self, text):
        if self.current == "title" and text.strip():
            self.meta.add("title")
        if self.current == "style":
            self.css(text)

    def handle_endtag(self, tag):
        self.current = ""


def check(files):
    pages = {}
    for name, raw in files.items():
        ext = Path(name).suffix.lower()
        if ext not in {".html", ".htm", ".css"}:
            continue
        page = pages[name] = Page()
        text = raw.decode("utf-8-sig")
        if ext == ".css":
            page.css(text)
        else:
            try:
                page.feed(text)
                page.close()
            except ValueError as exc:
                raise ValueError(f"{name} 第 {page.getpos()[0]} 行 {exc}") from exc
            missing = {"title", "lang", "viewport"} - page.meta
            need(not missing, f"{name} 缺少 {sorted(missing)}")
    outgoing = 0
    for name, page in pages.items():
        for ref, navigate in page.links:
            u = urlsplit(ref)
            if u.scheme == "data" and not navigate:
                continue
            if navigate and u.scheme in {"https", "http", "mailto", "tel"}:
                outgoing += 1
                continue
            path = nfc(unquote(u.path, errors="strict"))
            need(not (u.scheme or u.netloc or ref.startswith("/") or path.startswith("/") or "\\" in path),
                 f"{name} 含外部依赖、根路径或无效链接，请改为相对文件")
            parts = name.split("/")[:-1]
            for part in path.split("/") if path else []:
                if part == "..":
                    need(parts, f"{name} 引用了站点外的路径")
                    parts.pop()
                elif part != ".":
                    safe_name(part)
                    parts.append(part)
            dest = "/".join(parts) if path else name
            need(dest in files, f"{name} 缺资源 {dest}")
            if u.fragment and dest in pages and not dest.lower().endswith(".css"):
                anchor = unquote(u.fragment)
                need(anchor.lower() == "top" or anchor in pages[dest].ids, f"{name} 锚点不存在")
    return {"files": sorted(files), "bytes": sum(map(len, files.values())), "external_links": outgoing}


def pack(files, folder, target):
    need(target.suffix.lower() == ".zip" and not target.resolve().is_relative_to(folder.resolve()),
         "请在成品目录以外选择新的 .zip 路径")
    with target.open("xb+") as handle:
        with zipfile.ZipFile(handle, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for name, raw in files.items():
                archive.writestr(name, raw)
        with zipfile.ZipFile(handle) as archive:
            need(archive.namelist() == list(files) and all(archive.read(k) == v for k, v in files.items()),
                 "打包复核失败")


def server(files, port=0):
    class Preview(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            if self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}":
                return self.send_error(403)
            key = nfc(unquote(self.path.partition("?")[0][1:])) or "index.html"
            if key not in files:
                return self.send_error(404)
            data = files[key]
            size = len(data)
            start, end = 0, size - 1
            # Support a single byte range for seeking. Ignore unsupported units
            # and multipart requests. No validators are available for If-Range.
            spec = self.headers.get("Range", "").strip()
            match = re.fullmatch(r"bytes=([0-9]{0,18})-([0-9]{0,18})", spec, re.I)
            if match and "If-Range" not in self.headers:
                first, last = match.groups()
                if first:
                    start = int(first)
                    if last:
                        end = min(end, int(last))
                else:
                    start = max(0, size - int(last or 0))
                if start > end:
                    self.send_response(416)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.send_header("Accept-Ranges", "bytes")
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                self.send_response(206)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
            else:
                self.send_response(200)
            self.send_header("Accept-Ranges", "bytes")
            mime = mimetypes.guess_type(key)[0] or "application/octet-stream"
            self.send_header("Content-Type", mime + ("; charset=utf-8" if mime.startswith("text/") else ""))
            self.send_header("Content-Length", str(end - start + 1))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                             "style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
                             "object-src 'none'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'")
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(memoryview(data)[start:end + 1])
                except (BrokenPipeError, ConnectionResetError):
                    pass  # A browser can cancel an earlier seek.

        do_HEAD = do_GET
    return ThreadingHTTPServer(("127.0.0.1", port), Preview)


def selftest():
    def reject(fn, *args):
        try:
            fn(*args)
        except (ValueError, OSError):
            return
        raise AssertionError(f"{fn.__name__} 未拒绝无效输入")

    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp) / "示例"
        root.mkdir()
        (root / "a.svg").write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg"/>')
        (root / "a.css").write_text("body{background:url('./a.svg')}")
        (root / "index.html").write_text('<html lang="en"><title>Demo</title>'
            '<meta name="viewport" content="width=device-width"><link rel="stylesheet" href="a.css">'
            '<img alt="Product" src="a.svg"><a href="#a" id="a">Demo</a></html>')
        row = dict(name="Demo", sku="A", currency="USD", priceMinor=199, stock=1,
                   canBuy=True, image="a.svg", alt="Product")
        path = root / "catalog.json"
        for bad in [[row, row], [dict(row, stock=0)], [dict(row, image="../a.svg")]]:
            path.write_text(json.dumps(bad))
            reject(catalog, path)
        path.write_text(json.dumps([row]))
        need(catalog(path)["buyable"] == 1, "目录检查失败")
        (root / "Thumbs.db").write_bytes(b"explorer thumbnail cache")
        (root / "assets").mkdir()
        (root / "assets" / "DESKTOP.INI").write_bytes(b"[.ShellClassInfo]")
        files = snapshot(root)
        need(all(Path(k).name.casefold() not in {"thumbs.db", "desktop.ini"} for k in files),
             "系统目录元数据不应出现在预览或导出中")
        check(files)
        reject(check, dict(files, **{"a.css": b"div{background:url(missing.png)}"}))
        reject(check, dict(files, **{"a.css": b"div{background:url(../outside.png)}"}))
        archive = Path(tmp) / "demo.zip"
        pack(files, root, archive)
        reject(pack, files, root, archive)
        reject(pack, files, root, root / "in.zip")
        (root / ".env").write_text("sample")
        reject(snapshot, root)
        with server(files) as httpd:
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                for url, status in [("/", 200), ("/a.svg", 200), ("/.env", 404), ("/%2e%2e/a.svg", 404)]:
                    conn = http.client.HTTPConnection(*httpd.server_address, timeout=4)
                    try:
                        conn.request("GET", url)
                        response = conn.getresponse()
                        need(response.status == status, f"HTTP {url} 响应错误")
                        if status == 200:
                            need(response.read() == files[url[1:] or "index.html"], "预览内容错误")
                    finally:
                        conn.close()
                size = len(files["a.svg"])
                for method, spec, status, span, body in [
                    ("GET", "2-5", 206, "2-5", files["a.svg"][2:6]),
                    ("HEAD", "2-5", 206, "2-5", b""),
                    ("GET", "-4", 206, f"{size - 4}-{size - 1}", files["a.svg"][-4:]),
                    ("GET", f"{size}-", 416, "*", b""),
                    ("HEAD", "7-1", 416, "*", b""),
                ]:
                    conn = http.client.HTTPConnection(*httpd.server_address, timeout=4)
                    try:
                        conn.request(method, "/a.svg", headers={"Range": "bytes=" + spec})
                        response = conn.getresponse()
                        need(response.status == status and response.read() == body
                             and response.getheader("Accept-Ranges") == "bytes"
                             and response.getheader("Content-Range") == f"bytes {span}/{size}"
                             and response.getheader("Content-Length") == ("4" if status == 206 else "0"),
                             f"HTTP 字节范围验证失败 {method} {spec}")
                    finally:
                        conn.close()
            finally:
                httpd.shutdown()
                thread.join()
    return {"selftest": "PASS", "tested": ["catalog", "check", "pack", "preview"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("selftest", help="使用临时样例复测四个工具")
    sub.add_parser("catalog", help="检查商品目录 JSON").add_argument("source", type=Path)
    for name in ("check", "pack", "preview"):
        command = sub.add_parser(name)
        command.add_argument("folder", type=Path)
        if name == "pack":
            command.add_argument("target", type=Path)
        if name == "preview":
            command.add_argument("--port", type=int, default=0)
            command.add_argument("--minutes", type=int, default=30)
    args = parser.parse_args()
    if args.action == "selftest":
        return selftest()
    if args.action == "catalog":
        return catalog(args.source)
    files = snapshot(args.folder)
    result = check(files)
    if args.action == "pack":
        pack(files, args.folder, args.target)
        result["verified_zip"] = str(args.target)
    if args.action == "preview":
        need(0 <= args.port <= 65535 and 1 <= args.minutes <= 240, "端口或时长超出范围")
        with server(files, args.port) as httpd:
            print(f"http://127.0.0.1:{httpd.server_port}/  Ctrl+C 停止", flush=True)
            httpd.timeout = 0.5
            stop = time.monotonic() + args.minutes * 60
            try:
                while time.monotonic() < stop:
                    httpd.handle_request()
            except KeyboardInterrupt:
                pass
    return result


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    try:
        print(json.dumps(main(), ensure_ascii=False, indent=2))
    except (ValueError, OSError, RuntimeError, zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        sys.exit(f"检查失败  {exc}")
