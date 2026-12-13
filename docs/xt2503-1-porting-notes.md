# XT2503-1 porting notes

This note compares the connected XT2503-1 with the existing tree baseline. It records observations only; it does not claim the XT2503-1 is supported or that the tree builds or boots.

## Confirmed on the XT2503-1

- Device and board: `scout`, MediaTek `mt6878`, SKU `XT2503-1`.
- The Latin American XT2503-1 is sold with the MediaTek Dimensity 7300. Motorola uses different Dimensity branding in some markets; the board identifier is the useful porting identifier.
- Firmware: `A171SVCH.41-15-2`; system Android 17 / SDK 37; vendor Android 14 / SDK 34.
- Kernel: `6.1.157-android14-11-g14047afecd8b-ab16012876`.
- Dynamic partitions and Virtual A/B are enabled. The active slot at capture was `_b`.
- The device exposes `boot`, `vendor_boot`, `init_boot`, `dtbo`, `vbmeta`, `vbmeta_system`, and `super` partitions. `super` is 14,495,514,624 bytes; the active `main_b` group limit is 14,493,417,472 bytes.
- The vendor VINTF manifest reports target level 8. The readable kernel config identifies ARM64 with 4 KiB pages and does not set `CONFIG_ARCH_MEDIATEK`; this is the generic GKI config and does not establish whether separately loaded vendor modules contain MediaTek drivers.

## Difference from the current tree baseline

The root README describes stock `A171VCH.41-15` on `XT2503-2` (RETIN). Its kernel, DTB/DTBO, modules, vendor blobs, firmware pins, and SKU data were prepared from that factory package. The connected phone is `XT2503-1` on `A171SVCH.41-15-2`. Shared `scout` and `mt6878` identifiers make the tree a useful starting point, but do not prove those package files are interchangeable.

ADB's unprivileged shell cannot read the raw `boot_b`, `vendor_boot_b`, `init_boot_b`, or `dtbo_b` block devices. Do not put dumps of protected partitions or proprietary vendor blobs in this public device-tree repository.

## Next validation

Obtain the official factory package for the exact `XT2503-1` firmware family `A171SVCH.41-15-2` (or a documented compatible release). Compare its boot header, kernel, DTB/DTBO, ramdisks, module set, partition sizes, VINTF/SKU files, and firmware hashes with the XT2503-2 baseline. Then extract the vendor/system blobs from that package into a disposable local dump, run the tree's extraction tooling, and review every changed firmware pin and fixup. Build and device testing come after this comparison; the public tree currently says it has not yet been built or booted.
