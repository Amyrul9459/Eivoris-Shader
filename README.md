# EIVORIS PHOTON

EIVORIS PHOTON is a Photon-inspired Bedrock shader built on the NEWB X Legacy RenderDragon material pipeline. NEWB supplies the material architecture and Android compiler path; EIVORIS supplies its own water, underwater-lighting and color implementation. The target runtime is MTBinLoader2 on Android.

## EIVORIS PHOTON 0.2.3

### Water surface
- Five non-symmetric directional wave bands plus two low-frequency swells, evaluated in world space.
- Faster wave evolution (2.05x time scale), increased displacement and deeper asymmetric trough profile.
- Broad exponential sun glint to reduce sharp highlight artifacts and visible interference patterns.
- Vertex displacement and analytic surface gradients are computed together to avoid repeated wave sampling.
- Increased wave height slightly and brought the near-field displacement into focus while fading distant geometry to reduce shimmer.
- Fresnel reflection of the environment sky, a broad soft sun highlight, a moon glint and source-colored torch sparkle.
- Rain reduces reflection energy.

### Underwater
- Two differently oriented world-space animated caustic fields create broken light patches without the old 16-block tiled repetition.
- Underwater ambient light shifts toward blue-green rather than remaining neutral.
- A RenderChunk fog-stage patch adds shallow-to-deep teal absorption using the existing fog varying and environment flag.
- The patch adds no new sampler, render target, material, or uniform, preserving the current MTBinLoader2 material interface.

### Lighting
- Brighter, more balanced daylight with lifted sky ambient.
- Warm, source-colored torch emission.
- Softer crevice darkening and restrained foliage lift.
- Vanilla cloud material remains untouched.

## Important reflection limitation

The current RenderChunk material exposes sky/environment reflection but does not expose a scene-color or reflection render target. Therefore this version does **not** claim full screen-space reflection of arbitrary objects such as docks, trees, or terrain. True object reflection requires a compatible scene-color/depth capture or a dedicated reflection pass supplied by the runtime/material loader. Faking those reflections with a procedural sky would be misleading.

## Performance and geometry constraints

Water displacement runs in the existing RenderChunk vertex stage and uses analytic derivatives; no additional texture fetch is added to the water field. The GPU still receives Minecraft's original water mesh, so the shader cannot add tessellation where the game does not provide vertices. Visual smoothness and performance must be confirmed on an Android device.

## Build and test

GitHub Actions builds an Android .mcpack against NEWB X Legacy and validates that the package contains a manifest and compiled .material.bin files. Import the pack through MTBinLoader2 and test it in Minecraft; a successful CI build confirms compilation and package structure, not in-game visual quality.

## Project structure

- `src/eivoris/config.h` — EIVORIS configuration overlay.
- `src/eivoris/functions/water.h` — EIVORIS water displacement and shading.
- `src/eivoris/functions/lighting.h` — EIVORIS lighting and caustics.
- `scripts/apply_eivoris_renderchunk.py` — targeted underwater fog integration.
- `.github/workflows/build-shader.yml` — Android build and material-bin validation.

## Upstream and licensing

NEWB X Legacy source: https://github.com/devendrn/newb-x-mcbe

The upstream source is MIT-licensed. EIVORIS retains its own project identity and visual implementation; upstream source and notices remain attributed.
