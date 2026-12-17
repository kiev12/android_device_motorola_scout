# Device tree for Motorola Edge 60 Fusion (`scout`)

LineageOS 24.0 device tree targeted here at the Latin American XT2503-1 (MediaTek Dimensity 7300,
board `mt6878`). Other regional models share the board name but still need their own validation.
It is modelled on the official LineageOS Motorola MediaTek trees (`lyriq`): prebuilt stock GKI
kernel, stock vendor blobs, and HALs built from `hardware/mediatek` / `hardware/motorola`.

## Device facts (from stock A171SVCH.41-15-2, `XT2503-1`, DN)

| | |
|---|---|
| SoC | MediaTek mt6878, arm64 **64-bit only** (`ro.product.cpu.abilist32` empty) |
| Kernel | GKI 6.1 (`android14-6.1`), boot header v4, kernel in `boot`, ramdisk in `init_boot` |
| Load addresses | kernel `0x40000000`, ramdisk `0x66f00000`, tags/dtb `0x47c80000`, cmdline `bootopt=64S3,32N2,64N2` |
| Partitions | boot / vendor_boot 64 MiB, init_boot / dtbo 8 MiB, Virtual A/B |
| Super | 14495514624 bytes, group `main` 14493417472 |
| Stock split | vendor/boot = Android 14 HAL build (board API 34), system/product = Android 17 |
| SKUs | `b bn bne d dn dne` (single/dual SIM × NFC × eSE) |

## Layout

| Path | What |
|---|---|
| `BoardConfig.mk`, `device.mk`, `lineage_scout.mk` | Board and product configuration |
| `proprietary-files.txt` | 3018 stock blob paths (generated, see below) |
| `proprietary-firmware.txt` | 18 A/B firmware images, SHA-1 pinned to A171SVCH.41-15-2 |
| `extract-files.py`, `setup-makefiles.py` | lineage-24.0 extract-utils scripts + blob fixups |
| `init/` | Vendor init scripts, `ueventd`, `fstab.mt6878`, recovery rc (from stock, as source) |
| `sku/` | ODM VINTF manifests and permissions per SKU |
| `vintf/` | Device manifest + compatibility matrix |
| `config.fs` | Vendor AIDs (from stock `/vendor/etc/group`) |
| `libshims/aee` | No-op `libaed` for `system_ext/lib64/libmvpu_config.mtk.so` |
| `prebuilts/` | **Not in git.** Optional local fallback for `device/motorola/scout-kernel` (separate repo). Kernel, DTB, DTBO, first-stage modules, vendor/system_dlkm images |

## Getting the prebuilts and blobs

Use the exact XT2503-1 factory package (`SCOUT_G_SYS_A171SVCH.41_15_2_subsidy_DEFAULT_regulatory_DEFAULT_cid50_CFC.xml`). Its kernel and five DTBO overlays match the XT2503-2 package, but six loaded kernel modules differ, so refresh the module and vendor blob prebuilts from this package before building.

```bash
# Kernel, DTB, DTBO, modules and dlkm images -> prebuilts/
python3 device/motorola/scout/tools/extract_stock_prebuilts.py \
  --stock-dir /path/to/factory-directory \
  --partitions-dir /path/to/super-partitions-directory

# Blobs -> vendor/motorola/scout (point at a dump dir with vendor/ system/ system_ext/ + *.img)
cd device/motorola/scout && ./extract-files.py <dump-dir>
```

`extract-files.py` restructures a system-as-root dump in place, so give it a disposable copy.
The prebuilts script requires Python 3 and a factory directory containing `flashfile.xml` and the
boot images. Extract `vendor_dlkm_a.img` and `system_dlkm_a.img` from `super` into the partitions
directory first. The script refuses to overwrite an existing output directory. Use `--output` to
choose a new location when refreshing an existing set.

## How the blob list was made

`proprietary-files.txt` was generated from the extracted stock partitions:

- every file in `/vendor` plus the MediaTek IMS / video-telephony / NN parts of `/system_ext`;
- minus files the build generates (`build.prop`, SELinux, VINTF manifest, `fs_config`, init scripts),
  AOSP-built tools/libraries, HALs built from `hardware/mediatek` (audio wrapper, bluetooth, boot, health,
  memtrack, usb, vibrator, Wi-Fi), 32-bit leftovers, and overlays that target Google-only packages;
- AOSP interface libraries are dropped when their exact version exists in lineage-24.0, kept otherwise;
- platform `mt6878/` libraries carry `SYMLINK=` entries, flags and renames follow `lyriq` where paths match.

Every blob's ELF `NEEDED` list is resolved against the blob set, LLNDK, VNDK v34 and AOSP; the run report
is kept next to the dump (`blob_report.txt`). All 3,018 listed paths and fixup inputs were checked against
the XT2503-1 factory package. A full extract-utils run and build against that package remain pending.

**Licensing note:** `vendor/app/mcRegistry/03020000000000000000000000000000.tabin` (fingerprint trustlet)
is built with the Megvii fingerprint SDK. It is required for the sensor; do not publish the extracted
vendor repository.

## Status

Not yet built or booted. Open items: SELinux device policy, decompiled source overlays,
fingerprint/touch/haptics tuning, and moving thermal/power to source HALs (needs on-device testing).
