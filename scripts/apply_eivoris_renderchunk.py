from pathlib import Path

# Patch only the RenderChunk vertex fog stage. No new material, sampler or
# engine uniform is introduced, preserving the MTBinLoader2 material layout.
path = Path("upstream/src/materials/RenderChunk/vertex.sc")
source = path.read_text()

anchor = """  fogColor.rgb = nlRenderSky(skycol, env, viewDir, t, true);
  fogColor.a = nlRenderFogFade(relativeDist, FogColor.rgb, FogAndDistanceControl.xy);"""

replacement = """  fogColor.rgb = nlRenderSky(skycol, env, viewDir, t, true);
  fogColor.a = nlRenderFogFade(relativeDist, FogColor.rgb, FogAndDistanceControl.xy);

  // EIVORIS underwater depth fog. Use the existing fog varying and the
  // existing environment flag; no screen-space texture or extra pass needed.
  if (env.underwater) {
    float waterDepth = max(relativeDist, 0.0);
    float depthBlend = smoothstep(0.06, 0.82, waterDepth);
    vec3 shallowWaterFog = vec3(0.018, 0.235, 0.285);
    vec3 deepWaterFog = vec3(0.003, 0.026, 0.064);
    vec3 underwaterFogColor = mix(shallowWaterFog, deepWaterFog, depthBlend);
    underwaterFogColor = mix(underwaterFogColor, skycol.horizon, 0.12);
    float underwaterAbsorption = 1.0 - exp(-waterDepth * 2.15);
    fogColor.rgb = underwaterFogColor;
    fogColor.a = max(fogColor.a, 0.84 * underwaterAbsorption);
  }"""

if anchor in source:
    source = source.replace(anchor, replacement, 1)
elif replacement not in source:
    raise SystemExit("Could not locate RenderChunk fog insertion point; upstream source changed")

if "EIVORIS underwater depth fog" not in source:
    raise SystemExit("EIVORIS underwater fog patch was not applied")
if "sampler2D" in replacement or "uniform " in replacement:
    raise SystemExit("Unexpected sampler/uniform added to RenderChunk fog patch")

path.write_text(source)
print("Applied EIVORIS underwater depth fog to RenderChunk vertex shader.")
