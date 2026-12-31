"""Selectively inspect/extract members of large remote ZIPs using HTTP range requests."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import struct
import subprocess
import tempfile
import time
import zipfile
import zlib
from pathlib import Path

import httpx

SIDECAR_EXTS = (".shp", ".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx", ".qix")


class HTTPRangeReader(io.IOBase):
    def __init__(self, url: str, block_size: int = 512 * 1024, timeout: float = 60.0):
        self.url = url
        self.block_size = block_size
        self.client = httpx.Client(timeout=timeout, follow_redirects=True, headers={"User-Agent": "cr-kg-range-reader/0.1"})
        self._pos = 0
        self._cache: dict[int, bytes] = {}
        self.bytes_downloaded = 0
        self.http_requests = 0

        probe = self.client.get(url, headers={"Range": "bytes=0-0"})
        probe.raise_for_status()
        content_range = probe.headers.get("content-range", "")
        if probe.status_code == 206 and "/" in content_range:
            self._size = int(content_range.rsplit("/", 1)[1])
            self.url = str(probe.url)
        elif probe.status_code == 200 and probe.headers.get("content-length"):
            self._size = int(probe.headers["content-length"])
        else:
            raise RuntimeError(f"Server did not honour range probe: HTTP {probe.status_code} Content-Range={content_range!r}")
        self.bytes_downloaded = len(probe.content)
        self.http_requests = 1

    def size(self) -> int:
        return self._size

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self._pos

    def seek(self, offset: int, whence: int = io.SEEK_SET) -> int:
        if whence == io.SEEK_SET:
            pos = offset
        elif whence == io.SEEK_CUR:
            pos = self._pos + offset
        elif whence == io.SEEK_END:
            pos = self._size + offset
        else:
            raise ValueError(f"Invalid whence: {whence}")
        if pos < 0:
            raise ValueError("Negative seek position")
        self._pos = pos
        return self._pos

    def _fetch_block(self, index: int) -> bytes:
        if index in self._cache:
            return self._cache[index]
        start = index * self.block_size
        end = min(self._size, start + self.block_size) - 1
        if end < start:
            return b""
        chunk = None
        for attempt in range(3):
            self.http_requests += 1
            resp = self.client.get(self.url, headers={"Range": f"bytes={start}-{end}"})
            if resp.status_code == 206:
                chunk = resp.content
                break
            time.sleep(1 + attempt)
        if chunk is None:
            raise RuntimeError(f"Range {start}-{end} failed with HTTP status {resp.status_code}")
        if len(self._cache) > 32:
            self._cache.pop(next(iter(self._cache)))
        self._cache[index] = chunk
        self.bytes_downloaded += len(chunk)
        return chunk

    def read(self, n: int = -1) -> bytes:
        if self._pos >= self._size:
            return b""
        end_pos = self._size if n < 0 else min(self._size, self._pos + n)
        out = bytearray()
        pos = self._pos
        while pos < end_pos:
            idx = pos // self.block_size
            block = self._fetch_block(idx)
            if not block:
                break
            block_start = idx * self.block_size
            off = pos - block_start
            take = min(end_pos - pos, len(block) - off)
            out.extend(block[off : off + take])
            pos += take
        self._pos += len(out)
        return bytes(out)

    def close(self) -> None:
        self.client.close()
        super().close()


def _dos_datetime(date_time: tuple[int, int, int, int, int, int]) -> tuple[int, int]:
    year, month, day, hour, minute, second = date_time
    dostime = (hour << 11) | (minute << 5) | (second // 2)
    dosdate = (max(year - 1980, 0) << 9) | (month << 5) | day
    return dostime, dosdate


def extract_members(zf: zipfile.ZipFile, reader: HTTPRangeReader, targets: list[zipfile.ZipInfo]) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    need_7z: list[zipfile.ZipInfo] = []
    for info in targets:
        if info.compress_type in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2, zipfile.ZIP_LZMA):
            result[info.filename] = zf.read(info)
        else:
            need_7z.append(info)

    if need_7z:
        seven_zip = shutil.which("7z")
        if not seven_zip:
            raise RuntimeError(f"Members use unsupported compression types {sorted({i.compress_type for i in need_7z})} and '7z' is not installed")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            archive_path = tmp_path / "selected.zip"
            cd_entries = []
            offset = 0
            with archive_path.open("wb") as out:
                for info in need_7z:
                    reader.seek(info.header_offset)
                    lh = reader.read(30)
                    fn_len = struct.unpack("<H", lh[26:28])[0]
                    extra_len = struct.unpack("<H", lh[28:30])[0]
                    comp_start = info.header_offset + 30 + fn_len + extra_len
                    reader.seek(comp_start)
                    comp_data = reader.read(info.compress_size)
                    if len(comp_data) != info.compress_size:
                        raise IOError(f"Short read of compressed data for {info.filename}")

                    fn = info.filename.encode("utf-8")
                    dostime, dosdate = _dos_datetime(info.date_time)
                    flags = info.flag_bits & ~0x08
                    lh_new = struct.pack(
                        "<IHHHHHIIIHH",
                        0x04034B50, 20, flags, info.compress_type,
                        dostime, dosdate, info.CRC, info.compress_size, info.file_size, len(fn), 0,
                    )
                    local_offset = out.tell()
                    out.write(lh_new + fn + comp_data)
                    cd_entries.append(struct.pack(
                        "<4sHHHHHHIIIHHHHHII",
                        b"PK\x01\x02", 20, 20, flags, info.compress_type,
                        dostime, dosdate, info.CRC, info.compress_size, info.file_size,
                        len(fn), 0, 0, 0, 0, 0, local_offset,
                    ) + fn)

                cd_offset = out.tell()
                for entry in cd_entries:
                    out.write(entry)
                cd_size = out.tell() - cd_offset
                out.write(struct.pack("<IHHHHIIH", 0x06054B50, 0, 0, len(need_7z), len(need_7z), cd_size, cd_offset, 0))

            out_dir = tmp_path / "out"
            proc = subprocess.run([seven_zip, "x", "-y", "-bd", f"-o{out_dir}", str(archive_path)], capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(f"7z extraction failed ({proc.returncode}):\n{proc.stdout}\n{proc.stderr}")
            for info in need_7z:
                extracted_path = out_dir / info.filename
                data = extracted_path.read_bytes()
                crc = zlib.crc32(data) & 0xFFFFFFFF
                if crc != info.CRC or len(data) != info.file_size:
                    raise IOError(f"CRC/size mismatch extracting {info.filename}: crc {crc:#x} vs {info.CRC:#x}")
                result[info.filename] = data
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Direct ZIP download URL (supports HTTP Range)")
    parser.add_argument("--prj", action="store_true", help="Print contents of .prj members (up to --max-prj of them)")
    parser.add_argument("--max-prj", type=int, default=10)
    parser.add_argument("--filter", default="", help="Only list .shp members containing this substring (case-insensitive)")
    parser.add_argument("--extract-name", action="append", default=[], help="Exact member path(s) to extract with sidecars")
    parser.add_argument("--dest", type=Path, help="Extract selected members into this gitignored directory (must contain a 'data' path part)")
    parser.add_argument("--licence", default="")
    parser.add_argument("--licence-url", default="")
    args = parser.parse_args()

    reader = HTTPRangeReader(args.url)
    try:
        with zipfile.ZipFile(reader) as zf:
            infos = zf.infolist()
            files = [i for i in infos if not i.is_dir()]
            print(f"Archive size: {reader.size():,} bytes; central directory entries: {len(infos)} ({len(files)} files)")
            print(f"Read so far after opening: {reader.bytes_downloaded:,} bytes in {reader.http_requests} HTTP GETs")

            shps = [i for i in files if i.filename.lower().endswith(".shp")]
            tifs = [i for i in files if i.filename.lower().endswith((".tif", ".tiff"))]
            print(f"Summary: .shp={len(shps)}, .tif/.tiff={len(tifs)}, compression methods={sorted({i.compress_type for i in files})}")

            if args.filter:
                for i in shps:
                    if args.filter.lower() in i.filename.lower():
                        print(f"  SHP ctype={i.compress_type} {i.filename} uncompressed={i.file_size:,}")

            prjs = [i for i in files if i.filename.lower().endswith(".prj")]
            if args.prj and prjs:
                sample = extract_members(zf, reader, prjs[: args.max_prj])
                print(f"\nPRJ samples ({min(len(prjs), args.max_prj)} of {len(prjs)}):")
                for name, raw in sample.items():
                    print(f"  {name}: {raw.decode('utf-8', errors='replace').strip()}")

            if args.dest:
                resolved_dest = args.dest.resolve()
                if "data" not in resolved_dest.parts:
                    raise SystemExit("Refusing to extract raw source data outside a 'data/' directory (must stay gitignored)")
                if not args.extract_name:
                    raise SystemExit("--dest requires at least one --extract-name")
                args.dest.mkdir(parents=True, exist_ok=True)

                by_name = {i.filename: i for i in files}
                targets: list[zipfile.ZipInfo] = []
                for name in args.extract_name:
                    if name not in by_name:
                        raise SystemExit(f"Member not found in ZIP: {name}")
                    stem, ext = name.rsplit(".", 1)
                    for candidate in files:
                        cname = candidate.filename
                        if ext.lower() == "shp" and "." in cname and cname.rsplit(".", 1)[0] == stem and cname.rsplit(".", 1)[1].lower() in (e[1:] for e in SIDECAR_EXTS):
                            targets.append(candidate)
                        elif cname == name:
                            targets.append(candidate)

                data_map = extract_members(zf, reader, targets)
                extracted = []
                for info in targets:
                    raw = data_map[info.filename]
                    out = args.dest / info.filename
                    out.parent.mkdir(parents=True, exist_ok=True)
                    out.write_bytes(raw)
                    extracted.append({"file": str(out.relative_to(args.dest)), "member": info.filename, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
                    print(f"  Extracted {info.filename} -> {out} ({len(raw):,} bytes)")

                manifest = {
                    "source_url": args.url,
                    "resolved_download_url": reader.url,
                    "retrieved_utc_epoch": int(time.time()),
                    "licence": args.licence,
                    "licence_url": args.licence_url,
                    "bytes_downloaded_over_http": reader.bytes_downloaded,
                    "http_get_requests": reader.http_requests,
                    "files": extracted,
                }
                (args.dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
                print(f"\nManifest: {args.dest / 'manifest.json'}; total HTTP bytes downloaded: {reader.bytes_downloaded:,} of {reader.size():,} ({100.0 * reader.bytes_downloaded / reader.size():.3f}%)")
    finally:
        reader.close()


if __name__ == "__main__":
    main()
