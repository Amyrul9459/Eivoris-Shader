# EIVORIS Shader

EIVORIS is built on NEWB X Legacy for Minecraft Bedrock RenderDragon and Android material-bin loading.

## Version 0.2.5 — water and underwater pass

- Asymmetric four-band world-space water displacement: troughs can descend to 0.5 block while crests are limited to 0.075 block.
- Analytic wave gradients are used for reflection normals; this avoids repeated finite-difference height evaluations.
- Underwater lighting uses world-space animated caustic bands rather than block-local tiled coordinates.
- Underwater fog receives a blue-green tint and distance-dependent opacity; underwater screen-space distortion is increased but bounded.
- The wave field uses four sine bands and analytic derivatives to reduce the cost of the previous multi-octave noise field.

## Important geometry limitation

RenderChunk can only displace vertices supplied by Minecraft; it cannot subdivide the water mesh. A 0.5-block trough therefore depends on the density and layout of the vanilla water surface mesh. The vertex shader cannot guarantee a smooth continuous ocean surface if the source mesh has too few vertices. The build must be imported and visually tested in Minecraft.

## Build and validation

GitHub Actions builds an Android mcpack using NEWB X Legacy and validates the presence of compiled material.bin files and a valid manifest. A successful build is not proof of in-game visual correctness. MTBinLoader2 is the intended Android loader.

## Project structure

- src/eivoris/config.h — EIVORIS rendering configuration.
- src/eivoris/functions/water.h — water displacement and reflection.
- scripts/apply_bsl_lighting.py — lighting and underwater integration patch.
- .github/workflows/build-shader.yml — Android build pipeline.

## Upstream and licensing

NEWB X Legacy: https://github.com/devendrn/newb-x-mcbe

The upstream source is MIT-licensed. Upstream attribution and notices remain in the pack.
