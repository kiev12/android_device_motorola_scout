#!/usr/bin/env python3
"""
simg2img.py - convierte imagenes "sparse" de Android a una imagen cruda (raw).

Uso:
    python simg2img.py salida.img "carpeta\\super.img_sparsechunk.*"

Acepta comodines (*), que ordena en orden numerico (0, 1, 2 ... 10, 11),
o una lista de archivos que se une EN EL ORDEN en que se escribe.
Solo usa la libreria estandar de Python.
"""
import glob
import re
import struct
import sys
import os

SPARSE_MAGIC = 0xED26FF3A
CHUNK_RAW = 0xCAC1
CHUNK_FILL = 0xCAC2
CHUNK_DONT_CARE = 0xCAC3
CHUNK_CRC32 = 0xCAC4

BUF = 8 * 1024 * 1024


def copy_exact(src, dst, n):
    while n > 0:
        data = src.read(min(BUF, n))
        if not data:
            raise EOFError("el archivo termina antes de lo esperado")
        dst.write(data)
        n -= len(data)


def write_fill(dst, pattern, n):
    # pattern son 4 bytes; n es multiplo de 4 (bloques de 4096 como minimo)
    block = pattern * (BUF // 4)
    while n > 0:
        take = min(len(block), n)
        dst.write(block[:take])
        n -= take


def convert(output, inputs):
    out_pos = 0
    with open(output, "wb") as out:
        for path in inputs:
            with open(path, "rb") as f:
                hdr = f.read(28)
                if len(hdr) < 28:
                    raise ValueError(f"{path}: archivo demasiado corto")
                (magic, major, minor, file_hdr_sz, chunk_hdr_sz,
                 blk_sz, total_blks, total_chunks, _crc) = struct.unpack("<IHHHHIIII", hdr)
                if magic != SPARSE_MAGIC:
                    raise ValueError(f"{path}: no es una imagen sparse de Android")
                if major != 1:
                    raise ValueError(f"{path}: version sparse {major}.{minor} no soportada")
                if file_hdr_sz > 28:
                    f.read(file_hdr_sz - 28)

                written_blks = 0
                for _ in range(total_chunks):
                    ch = f.read(chunk_hdr_sz)
                    if len(ch) < 12:
                        raise ValueError(f"{path}: cabecera de chunk incompleta")
                    ctype, _res, chunk_blks, total_sz = struct.unpack("<HHII", ch[:12])
                    nbytes = chunk_blks * blk_sz
                    if ctype == CHUNK_RAW:
                        copy_exact(f, out, nbytes)
                    elif ctype == CHUNK_FILL:
                        pattern = f.read(4)
                        write_fill(out, pattern, nbytes)
                    elif ctype == CHUNK_DONT_CARE:
                        out.seek(nbytes, os.SEEK_CUR)
                    elif ctype == CHUNK_CRC32:
                        f.read(4)
                        continue
                    else:
                        raise ValueError(f"{path}: tipo de chunk desconocido 0x{ctype:04X}")
                    out_pos += nbytes
                    written_blks += chunk_blks

                if written_blks != total_blks:
                    raise ValueError(
                        f"{path}: se esperaban {total_blks} bloques y salieron {written_blks}")
                print(f"{os.path.basename(path)}: {written_blks * blk_sz / 1048576:.0f} MiB")

        # si el ultimo chunk fue "don't care", extiende el archivo hasta el final
        out.truncate(out_pos)
    print(f"Listo: {output} ({out_pos / 1073741824:.2f} GiB)")


def natural_key(path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path)]


def expand(args):
    files = []
    for a in args:
        if any(c in a for c in "*?["):
            found = sorted(glob.glob(a), key=natural_key)
            if not found:
                raise SystemExit(f"No se encontro ningun archivo para: {a}")
            files.extend(found)
        else:
            files.append(a)
    return files


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    files = expand(sys.argv[2:])
    print(f"{len(files)} archivos, de {os.path.basename(files[0])} a {os.path.basename(files[-1])}")
    convert(sys.argv[1], files)


if __name__ == "__main__":
    main()
