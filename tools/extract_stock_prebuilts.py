#!/usr/bin/env python3
"""Extract local Scout boot prebuilts from a factory package and super partitions."""

import argparse
import hashlib
import shutil
import struct
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath


def aligned(value, page=4):
    return (value + page - 1) // page * page


def u32(data, offset):
    return struct.unpack_from("<I", data, offset)[0]


def legacy_lz4(data):
    """Decode the legacy LZ4 frames used by the vendor ramdisk."""
    if data[:4] != b"\x02\x21\x4c\x18":
        raise ValueError("Expected a legacy LZ4 frame")
    pos, result = 4, bytearray()
    limit = 8 * 1024 * 1024
    while pos < len(data):
        if pos + 4 > len(data):
            if any(data[pos:]):
                raise ValueError("Truncated LZ4 block header")
            break
        size = u32(data, pos)
        pos += 4
        if size == 0:
            if any(data[pos:]):
                raise ValueError("Unexpected bytes after LZ4 frame")
            break
        raw, size = bool(size & 0x80000000), size & 0x7fffffff
        block = data[pos:pos + size]
        pos += size
        if len(block) != size:
            raise ValueError("Truncated LZ4 block")
        if raw:
            if size > limit:
                raise ValueError("Oversized LZ4 block")
            result.extend(block)
            continue
        i, decoded = 0, bytearray()

        def length(initial):
            nonlocal i
            value = initial
            if initial == 15:
                while True:
                    if i >= len(block):
                        raise ValueError("Truncated LZ4 length")
                    extra = block[i]
                    i += 1
                    value += extra
                    if extra != 255:
                        break
            return value

        while i < len(block):
            token = block[i]
            i += 1
            literals = length(token >> 4)
            if i + literals > len(block) or len(decoded) + literals > limit:
                raise ValueError("Invalid LZ4 literals")
            decoded.extend(block[i:i + literals])
            i += literals
            if i == len(block):
                break
            if i + 2 > len(block):
                raise ValueError("Truncated LZ4 offset")
            offset = int.from_bytes(block[i:i + 2], "little")
            i += 2
            match = length(token & 15) + 4
            if not offset or offset > len(decoded) or len(decoded) + match > limit:
                raise ValueError("Invalid LZ4 match")
            pattern = decoded[-offset:]
            repeats, remainder = divmod(match, offset)
            decoded.extend(pattern * repeats)
            decoded.extend(pattern[:remainder])
        result.extend(decoded)
    return bytes(result)


def extract_modules(cpio, destination):
    pos, count = 0, 0
    while pos + 110 <= len(cpio):
        if cpio[pos:pos + 6] not in (b"070701", b"070702"):
            raise ValueError("Invalid newc archive")
        size = int(cpio[pos + 54:pos + 62], 16)
        name_size = int(cpio[pos + 94:pos + 102], 16)
        start = pos + 110
        end = start + name_size
        if not name_size or end > len(cpio) or cpio[end - 1] != 0:
            raise ValueError("Invalid newc filename")
        name = cpio[start:end - 1].decode("utf-8")
        content = aligned(end)
        if content + size > len(cpio):
            raise ValueError("Truncated newc entry")
        if name == "TRAILER!!!":
            return count
        if "/modules/" in name and name.endswith(".ko"):
            relative = name.split("/modules/", 1)[1]
            path = PurePosixPath(relative)
            if not relative or path.is_absolute() or ".." in path.parts or "\\" in relative or ":" in relative:
                raise ValueError("Unsafe module path")
            target = destination.joinpath(*path.parts)
            payload = cpio[content:content + size]
            if target.exists() and target.read_bytes() != payload:
                raise ValueError(f"Conflicting module: {relative}")
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(payload)
            count += 1
        pos = aligned(content + size)
    raise ValueError("Missing newc trailer")


def verify_factory_images(stock, names):
    root = ET.parse(stock / "flashfile.xml").getroot()
    hashes = {node.attrib["filename"]: node.attrib["MD5"].lower()
              for node in root.iter("step") if "filename" in node.attrib and "MD5" in node.attrib}
    for name in names:
        if name not in hashes:
            raise ValueError(f"No MD5 in flashfile.xml for {name}")
        digest = hashlib.md5()
        with (stock / name).open("rb") as image:
            for chunk in iter(lambda: image.read(8 * 1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != hashes[name]:
            raise ValueError(f"MD5 mismatch: {name}")


def extract(stock, partitions, tree, output):
    names = ("boot.img", "vendor_boot.img", "init_boot.img", "dtbo.img")
    verify_factory_images(stock, names)
    boot = (stock / "boot.img").read_bytes()
    if boot[:8] != b"ANDROID!" or u32(boot, 40) != 4:
        raise ValueError("Expected a version 4 boot image")
    kernel_size = u32(boot, 8)
    if not kernel_size or 4096 + kernel_size > len(boot):
        raise ValueError("Invalid boot kernel size")
    (output / "kernel").write_bytes(boot[4096:4096 + kernel_size])
    del boot

    vb = (stock / "vendor_boot.img").read_bytes()
    if vb[:8] != b"VNDRBOOT" or u32(vb, 8) != 4:
        raise ValueError("Expected a version 4 vendor_boot image")
    page = u32(vb, 12)
    if page < 2048 or page > 65536 or page & (page - 1):
        raise ValueError("Invalid vendor_boot page size")
    ramdisk_size, header_size, dtb_size = u32(vb, 24), u32(vb, 2096), u32(vb, 2100)
    table_size, entries, entry_size = struct.unpack_from("<III", vb, 2112)
    ramdisk = aligned(header_size, page)
    dtb = aligned(ramdisk + ramdisk_size, page)
    table = aligned(dtb + dtb_size, page)
    if not dtb_size or entry_size < 44 or table_size != entries * entry_size or table + table_size > len(vb):
        raise ValueError("Invalid vendor_boot layout")
    (output / "dtb").mkdir()
    (output / "dtb" / "mt6878.dtb").write_bytes(vb[dtb:dtb + dtb_size])
    modules = output / "modules" / "vendor_ramdisk"
    modules.mkdir(parents=True)
    count = 0
    for index in range(entries):
        size, offset, _ = struct.unpack_from("<III", vb, table + index * entry_size)
        if offset + size > ramdisk_size:
            raise ValueError("Invalid vendor ramdisk fragment")
        fragment = vb[ramdisk + offset:ramdisk + offset + size]
        if not fragment:
            continue
        archive = legacy_lz4(fragment) if fragment[:4] == b"\x02\x21\x4c\x18" else fragment
        count += extract_modules(archive, modules)
    if not count:
        raise ValueError("No kernel modules found in vendor ramdisk")
    for filename in ("modules.load.vendor_ramdisk", "modules.load.vendor_ramdisk_recovery"):
        for line in (tree / filename).read_text(encoding="utf-8").splitlines():
            if line.strip() and not (modules / Path(line.strip()).name).is_file():
                raise ValueError(f"Missing first-stage module: {line}")
    for name in names:
        shutil.copy2(stock / name, output / name)
    for name in ("vendor_dlkm", "system_dlkm"):
        shutil.copy2(partitions / f"{name}_a.img", output / f"{name}.img")
    return count


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stock-dir", type=Path, required=True, help="Factory directory with boot images and flashfile.xml")
    parser.add_argument("--partitions-dir", type=Path, required=True, help="Directory with vendor_dlkm_a.img and system_dlkm_a.img")
    parser.add_argument("--tree-dir", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, help="New output directory (default: tree-dir/prebuilts)")
    args = parser.parse_args()
    output = (args.output or args.tree_dir / "prebuilts").resolve()
    if output.exists():
        parser.error(f"Output already exists: {output}. Choose a new directory with --output")
    try:
        with tempfile.TemporaryDirectory(prefix="scout-prebuilts-", dir=output.parent) as temp:
            staged = Path(temp) / "prebuilts"
            staged.mkdir()
            count = extract(args.stock_dir, args.partitions_dir, args.tree_dir, staged)
            staged.rename(output)
    except (OSError, ValueError, struct.error, ET.ParseError) as error:
        parser.exit(1, f"Extraction failed: {error}\n")
    print(f"Extracted {count} first-stage modules and boot images to {output}")


if __name__ == "__main__":
    main()
