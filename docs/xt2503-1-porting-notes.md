# XT2503-1 porting notes

This note compares the connected XT2503-1 with the device tree's original stock baseline. It records observations only; the tree has not been built or booted on the XT2503-1.

## Confirmed on the XT2503-1

- Device and board: `scout`, MediaTek `mt6878`, model `XT2503-1`.
- Product hardware SKU: `dn`. The connected `/vendor/odm/etc/vintf/manifest_dn.xml` contains the same 20 HAL name/version/instance entries as this tree's `sku/manifest_dn.xml`.
- The Latin American XT2503-1 is sold with the MediaTek Dimensity 7300. The board identifier is the useful porting identifier across market variants.
- Installed firmware: `A171SVCH.41-15-2`; system Android 17 / SDK 37; vendor Android 14 / SDK 34.
- Kernel release: `6.1.157-android14-11-g14047afecd8b-ab16012876`.
- Dynamic partitions and Virtual A/B are enabled. The active slot at capture was `_b`.
- `super` is 14,495,514,624 bytes; the active `main_b` group limit is 14,493,417,472 bytes.
- The vendor VINTF manifest reports target level 8. The readable kernel config identifies ARM64 with 4 KiB pages and does not set `CONFIG_ARCH_MEDIATEK`; this is the generic GKI config and does not establish whether separately loaded vendor modules contain MediaTek drivers.

## Exact XT2503-1 factory package

The local factory package `SCOUT_G_SYS_A171SVCH.41_15_2_subsidy_DEFAULT_regulatory_DEFAULT_cid50_CFC.xml` identifies itself as `scout_g_sys-user 17 A171SVCH.41-15-2 59c3a-7c6857` and gives fingerprint `motorola/scout_g_sys/scout:17/A171SVCH.41-15-2/59c3a-7c6857:user/release-keys`, matching the connected phone's reported build. It includes `boot.img`, `vendor_boot.img`, `init_boot.img`, `dtbo.img`, and MediaTek firmware images. The flash script also includes destructive partition operations; do not run it for this source comparison.

The tree's `proprietary-firmware.txt` was pinned to stock `A171VCH.41-15` (the XT2503-2 baseline). All 18 listed firmware image hashes differ in this XT2503-1 package; the pins have now been updated to the exact XT2503-1 package. `preloader.img` and `efuse.img` remain excluded from the firmware list.

The boot image headers are version 4 in both packages. Their embedded kernel payloads are exactly the same size (14,108,811 bytes) and have the same SHA-256 (`cf0de7380c317db223e834df07f04d683d87b4c1a314d5a6742f7c5349c04c6d`). The DTBO tables also have matching headers and all five extracted overlay entries have identical sizes, flags, and SHA-256 hashes. Full `boot.img` and `dtbo.img` files still have different hashes, so the comparison should preserve this distinction between identical kernel/overlay payloads and other image bytes.

Both `init_boot` and `vendor_boot` ramdisks were decompressed and their CPIO files compared. The `init_boot` ramdisk has 24 entries in each build; only `system/etc/ramdisk/build.prop` differs (953 bytes vs. 947 bytes). The `vendor_boot` ramdisk has 741 entries in each build. Module filenames and load lists, fstab files, and init rules match. Only `lib/modules/mediatek-drm.ko` (5,822,792 vs. 5,822,264 bytes) and `prop.default` (36,015 vs. 35,934 bytes) differ there.

The `vendor_boot` ramdisk contains 217 kernel modules in both builds, with the same filenames; only `mediatek-drm.ko` has a different hash. The `vendor_dlkm` partition contains 234 modules in each build; five differ (`apusys.ko`, `camera_eeprom_v4l2.ko`, `imgsensor-glue.ko`, `imgsensor.ko`, and `wlan_drv_gen4m_6878.ko`). The 60 `system_dlkm` modules match. The two ramdisk module load lists match exactly. Refresh the local kernel/module prebuilts from XT2503-1 before building.

The exact package's dynamic partition metadata is version 10.2. It contains `product_a`, `system_a` and `system_b`, `system_ext_a`, `vendor_a`, `system_dlkm_a`, and `vendor_dlkm_a`; the factory flash metadata maps the boot images to slot A and `super` to the logical partitions. The script also contains erase/flash operations; it was inspected but not run.

The package's vendor manifest is VINTF 7.0, target level 8; the framework manifest is version 9.0 with compatibility matrix level 8. The package's DN ODM manifest and this tree's `sku/manifest_dn.xml` have the same 20 HAL entries. The connected device reports `ro.boot.product.hardware.sku=dn`.

The tree lists 3,018 proprietary source paths. All 3,018 exist in both factory packages. Comparing those files found 2,916 identical and 102 changed between XT2503-2 and XT2503-1, including camera tuning data and several vendor libraries. Of the 951 listed files also present in the earlier connected-phone dump, all match the exact XT2503-1 package. All 51 extractor fixup inputs resolve after accounting for the three intentional rename destinations. Two fixup inputs changed between packages (`audio.primary.mediatek.so` and `libcodec2_mtk_venc.so`); the library names those fixups replace are still present in the XT2503-1 files. Proprietary blobs themselves remain local and are not included in this repository.

The tree configuration now identifies the XT2503-1 firmware and fingerprint, uses its 18 firmware hashes, and matches its vendor security patch level. Vendor AIDs were byte-for-byte identical between packages. Shared `scout`/`mt6878` identifiers and a matching SKU manifest still do not prove that other market variants have compatible hardware.

## Next work

Before building, extract the proprietary files and the changed kernel modules from the XT2503-1 package into the local vendor and kernel trees using the Lineage extract-utils tools, then verify that all configured fixups apply. The public tree has not yet been built or booted on this phone.
