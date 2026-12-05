# Synthetic glare-removal benchmark

images: 15  severities: weak, medium, strong  seeds: [0]
resolution: long edge 600px  |  rows: 315

### weak

| severity | method | PSNR ↑ | PSNR@glare ↑ | SSIM ↑ | ΔE76 ↓ |
|---|---|---|---|---|---|
| weak | no processing | 24.51 | 21.86 | 0.9457 | 5.92 |
| weak | illum. division | 19.35 | 17.88 | 0.9236 | 19.82 |
| weak | Retinex SSR | 15.02 | 13.86 | 0.7676 | 23.32 |
| weak | Retinex MSR | 15.07 | 12.69 | 0.7874 | 23.09 |
| weak | CLAHE-like | 18.88 | 16.10 | 0.6791 | 10.06 |
| weak | ours (mask+comp) | 22.41 | 22.27 | 0.9182 | 7.02 |
| weak | oracle upper bound | 29.14 | 31.86 | 0.9641 | 3.20 |

### medium

| severity | method | PSNR ↑ | PSNR@glare ↑ | SSIM ↑ | ΔE76 ↓ |
|---|---|---|---|---|---|
| medium | no processing | 18.27 | 17.05 | 0.7781 | 11.74 |
| medium | illum. division | 18.45 | 17.58 | 0.7733 | 20.15 |
| medium | Retinex SSR | 14.55 | 14.32 | 0.6344 | 24.93 |
| medium | Retinex MSR | 14.08 | 13.48 | 0.6595 | 24.83 |
| medium | CLAHE-like | 16.52 | 15.74 | 0.6123 | 14.32 |
| medium | ours (mask+comp) | 19.86 | 19.30 | 0.7610 | 10.67 |
| medium | oracle upper bound | 25.81 | 25.72 | 0.8381 | 4.76 |

### strong

| severity | method | PSNR ↑ | PSNR@glare ↑ | SSIM ↑ | ΔE76 ↓ |
|---|---|---|---|---|---|
| strong | no processing | 14.69 | 14.30 | 0.6399 | 17.36 |
| strong | illum. division | 16.25 | 15.90 | 0.6434 | 21.75 |
| strong | Retinex SSR | 14.25 | 14.21 | 0.4548 | 26.36 |
| strong | Retinex MSR | 13.69 | 13.53 | 0.4925 | 25.93 |
| strong | CLAHE-like | 14.75 | 14.46 | 0.5627 | 18.08 |
| strong | ours (mask+comp) | 16.47 | 16.20 | 0.6309 | 15.36 |
| strong | oracle upper bound | 22.80 | 22.65 | 0.6579 | 7.30 |
