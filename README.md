# EIVORIS Shader

EIVORIS targets Minecraft Bedrock RenderDragon on Android through MTBinLoader2. NEWB X Legacy remains the material-pipeline foundation.

## Version 0.3.1 — High-End Atmosphere & Dynamic Water

This build changes the lighting and water model in several coordinated passes.

### World and dimension atmosphere
- **Overworld:** lower highlight pressure, more restrained saturation, softened shadow contrast and a fuller sky-hemisphere contribution intended to reduce eye fatigue.
- **Nether:** warmer base illumination, a stronger ambient floor, lava-colored lower bounce, red mid-height haze and cooler upper atmospheric fill. Nether entities receive the same ambient lift.
- **The End:** layered violet, magenta and teal sky bands, height-dependent ambient fill and less uniform terrain illumination. End entities receive the dimensional ambient contribution as well.
- Existing material families are compiled together; the pack has no subpack selector and retains vanilla clouds.

### Water and underwater
- Multi-direction wave height is applied to water vertices, while the matching analytic slope drives reflection normals. This is geometric vertex displacement, not only a scrolling 2D normal animation.
- Sun and moon highlights use broad lobes for softer reflections; water opacity and Fresnel response vary with view angle.
- Underwater blocks and actor meshes receive animated clip-space vertex refraction. Underwater lighting adds layered caustics, blue-green scattering and depth-dependent fog intended to create a softer, hazier view.
- A near-interface shimmer is added to the water surface to make the transition more legible.

### Rendering limits — important
RenderDragon's material interface used here does not expose a scene-color texture or a post-process pass to these material shaders. Therefore this build cannot perform true screen-space refraction of the already-rendered scene, Gaussian blur, physically correct reflection of arbitrary terrain/entities, or a full SEUS PTGI underwater post-process. The underwater distortion bends geometry vertices and the fog/scattering approximates blur; it is not a sample of the framebuffer. The water mesh also has the engine's existing vertex density, so the shader cannot create new tessellation. The displacement is coherent across shared world-space vertices, but it is not a path-traced or tessellated ocean surface.

## Build and validation

GitHub Actions builds every material family declared by the NEWB X Legacy Android pipeline and validates the compiled .material.bin output, RenderChunk binary, pack manifest version and absence of subpacks. A successful build proves compilation and package structure, not visual correctness on a phone. In-game testing through MTBinLoader2 is still required for wave seams, entity distortion, and eye-comfort tuning.

## Project structure

- src/eivoris/config.h — global lighting, atmosphere and water parameters.
- src/eivoris/functions/water.h — geometric wave displacement and optical water response.
- scripts/apply_eivoris_031.py — dimension atmosphere and underwater integration patches.
- .github/workflows/build-shader.yml — reproducible Android material build.

## Upstream and licensing

NEWB X Legacy: https://github.com/devendrn/newb-x-mcbe

The upstream source is MIT-licensed. See THIRD_PARTY_NOTICES.md for attribution and notices.
