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

The current tree's `proprietary-firmware.txt` is pinned to stock `A171VCH.41-15` (the XT2503-2 baseline). SHA-1 comparison against this XT2503-1 package found all 18 listed firmware image hashes different. The old pins therefore must not be treated as validated for XT2503-1.

The boot image headers are version 4 in both packages. Their embedded kernel payloads are exactly the same size (14,108,811 bytes) and have the same SHA-256 (`cf0de7380c317db223e834df07f04d683d87b4c1a314d5a6742f7c5349c04c6d`). The DTBO tables also have matching headers and all five extracted overlay entries have identical sizes, flags, and SHA-256 hashes. Full `boot.img` and `dtbo.img` files still have different hashes, so the comparison should preserve this distinction between identical kernel/overlay payloads and other image bytes.

`vendor_boot.img` differs between the packages; its vendor ramdisk payload size differs by 289 bytes. `init_boot.img` also differs, with its ramdisk payload size differing by one byte. These payloads still need unpacking and comparison, especially the ramdisk module lists, firmware loading rules, and fstab/init files. The tree's kernel prebuilts and module set were prepared from the other release, so only the matching kernel payload and DTBO overlay payloads are confirmed so far.

The connected device reports `ro.boot.product.hardware.sku=dn`; the tree already has a matching DN manifest. Shared `scout`/`mt6878` identifiers and matching SKU manifest are useful evidence, but do not prove that the old kernel, DTB/DTBO, modules, or firmware are interchangeable.

## Next work

Unpack both packages' `vendor_boot` and `init_boot` ramdisks, compare their module lists, firmware loading rules, and fstab/init files, and inspect the package's partition metadata and system/vendor VINTF files. Then extract the system/vendor blobs into a disposable local dump, update the firmware pins for this target, and review all extraction/fixup changes. Keep proprietary images and blobs out of the public device-tree repository. Build and test only after the package comparison; the public tree has not yet been built or booted on this phone.
