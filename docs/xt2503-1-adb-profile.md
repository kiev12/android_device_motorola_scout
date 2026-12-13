# XT2503-1 live ADB profile

Observed on a Motorola Edge 60 Fusion (XT2503-1), build `A171SVCH.41-15-2`, using ADB. This is a device profile to support porting work; it does not claim that this variant is fully supported by this device tree.

## Device and software

- Product/device: `scout`
- SoC: MediaTek MT6878 (Dimensity 7300)
- CPU ABI: `arm64-v8a`
- Display density: 450 dpi
- Android system: Android 17, SDK 37
- System build: `A171SVCH.41-15-2` (`59c3a-7c6857`)
- System fingerprint: `motorola/scout_g_sysn/scout:17/A171SVCH.41-15-2/59c3a-7c6857:user/release-keys`
- Vendor image: Android 14, SDK 34
- Vendor fingerprint: `motorola/scout_g_vext/scout:14/A171SVCH.41-15-2/59c3a:user/release-keys`
- Security patch: 2026-11-01
- Kernel release: `6.1.157-android14-11-g14047afecd8b-ab16012876`

## Partition and boot details

- Bootloader: unlocked (reported by the connected device)
- Slot layout: A/B with virtual A/B
- `super` size: 14,495,514,624 bytes
- `main_b` maximum group size: 14,493,417,472 bytes

## Notes

These values were read from the connected XT2503-1. They may differ from other Edge 60 Fusion variants or firmware releases. The bootloader state is device-specific. No device serial number is included. Confirm partition names, sizes, firmware compatibility, and boot/recovery behavior against the exact target before building or flashing.
