# EIVORIS Shader — Cinematic Realism

**Version 0.3.0** is a source rewrite based on NEWB X Legacy for Minecraft Bedrock RenderDragon, Android ESSL and MaterialBinLoader2.

## Changes
- Filmic lighting profile with warmer highlights and cooler shadow tint.
- Rebalanced dawn, daylight, rain and night palette.
- Separate ambient profiles for Nether and End.
- Updated fog, weather, emissive and atmosphere tuning.
- Four-band world-space water displacement with analytic surface gradients.
- Softer sun reflection, moon glint, Fresnel response and underwater caustics.
- Underwater distortion and depth-tinted fog integration.

## Build and validation
The GitHub Actions workflow checks out NEWB X Legacy, overlays EIVORIS source, compiles the Android pack and verifies that the resulting archive contains a manifest and compiled `.material.bin` files.

A successful build proves compilation and package structure only. It does **not** prove that waves look smooth on the in-game water mesh, that all effects render correctly, or that performance is acceptable. Those require testing in Minecraft through MTBinLoader2.

## Known rendering constraint
RenderChunk can displace only vertices provided by Minecraft. It cannot add subdivisions to the vanilla water mesh. The apparent wave shape therefore depends on the source mesh density and may not form a continuous ocean surface on every view.

## Repository layout
- `src/eivoris/config.h` — rendering configuration.
- `src/eivoris/functions/water.h` — water displacement, normals and reflection.
- `scripts/apply_bsl_lighting.py` — lighting and underwater integration.
- `.github/workflows/build-shader.yml` — Android build and package validation.

## Target
- Minecraft Bedrock 1.26.60 target profile; minimum pack metadata remains compatible with 1.26.0.
- Android ESSL.
- RenderDragon + MTBinLoader2.
- No dependency on Vibrant Visuals.

## Upstream and licensing
Foundation: [NEWB X Legacy](https://github.com/devendrn/newb-x-mcbe). Preserve `LICENSE` and `THIRD_PARTY_NOTICES.md`; upstream attribution remains in the pack.
