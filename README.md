# EIVORIS Shader

EIVORIS targets Minecraft Bedrock RenderDragon on Android through MTBinLoader2 and uses NEWB X Legacy as its material pipeline foundation.

## Version 0.3.0 — realistic world-lighting foundation

This iteration moves the visual work to the world-lighting model before returning to geometric water displacement.

- ACES tone mapping with a more restrained exposure and color response.
- A day-to-night key-light transition: warm low-angle sunlight, neutral-warm midday light, and subdued cool moonlight.
- Hemisphere-style sky illumination that blends zenith and horizon colors according to available sky light.
- A controlled shadow floor and ambient-light falloff to retain depth without crushing enclosed areas.
- Warm practical torch lighting, with less artificial minimum-brightness lift.
- More natural sky and rain color values; vanilla cloud rendering remains the selected cloud mode.
- The existing water stability branch is retained for this iteration; large geometric water displacement is not claimed as solved.

## Rendering limits

This is a high-quality raster-lighting approximation within the RenderDragon material interface, not path tracing or full global illumination. The current terrain material does not expose a conventional per-pixel world normal or a depth buffer for a complete screen-space GI solution. The lighting pass therefore builds on the lightmap, vertex shade, sky model and material data that the engine actually supplies.

## Subpacks

The pack is built without subpacks. There are no alternate visual variants or empty "DEFAULT" selector in the resource-pack UI.

## Build and validation

GitHub Actions compiles the Android material binaries, verifies that the manifest version matches the pack version, and checks that no subpack metadata is emitted. A successful build confirms compilation and package structure; it does not prove in-game visual quality. Import through MTBinLoader2 and test daylight, dusk, night, rain, caves and torch-lit interiors.

## Project structure

- `src/eivoris/config.h` — rendering configuration.
- `src/eivoris/functions/water.h` — water reflection and stable optical wave normals.
- `scripts/apply_realistic_world_lighting.py` — world-lighting and underwater integration patch.
- `.github/workflows/build-shader.yml` — reproducible Android build pipeline.

## Upstream and licensing

NEWB X Legacy: https://github.com/devendrn/newb-x-mcbe

The upstream source is MIT-licensed. See `THIRD_PARTY_NOTICES.md` for attribution and notices.
