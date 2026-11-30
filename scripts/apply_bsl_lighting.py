from pathlib import Path
import re

path = Path("upstream/src/newb/config.h")
text = path.read_text()

# EIVORIS BSL-inspired lighting profile: brighter daylight, softer shadow floor,
# cooler ambient shadows and warm practical light sources.
values = {
    "NL_TONEMAP_TYPE": "4",
    "NL_GAMMA": "1.18",
    "NL_SUNLIGHT_INTENSITY": "3.15",
    "NL_TORCHLIGHT_INTENSITY": "1.28",
    "NL_SHADOW_INTENSITY": "0.58",
    "NL_MIN_LIGHTING_BOOST": "1.72",
    "NL_DAWN_SUNLIGHT_COL": "vec3(1.0,0.48,0.24)",
    "NL_NOON_SUNLIGHT_COL": "vec3(1.0,0.91,0.78)",
    "NL_NIGHT_MOONLIGHT_COL": "vec3(0.20,0.29,0.52)",
    "NL_OVERWORLD_TORCH_COL": "vec3(1.0,0.43,0.13)",
    "NL_UNDERWATER_TORCH_COL": "vec3(1.0,0.48,0.19)",
    "NL_NETHER_TORCH_COL": "vec3(1.0,0.36,0.10)",
    "NL_END_TORCH_COL": "vec3(1.0,0.58,0.27)",
    "NL_NETHER_AMBIENT": "vec3(2.35,1.42,1.10)",
    "NL_END_AMBIENT": "vec3(1.65,1.20,2.05)",
}
for key, value in values.items():
    pattern = rf"^\s*#define\s+{key}\s+[^\n]+$"
    replacement = f"#define {key} {value}"
    text, count = re.subn(pattern, replacement, text, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f"Could not patch exactly one definition for {key}")

# Enable subtle cool-shadow / warm-highlight color grading. The EIVORIS
# config overlay is self-contained and does not inherit upstream tint macros.
if "#define NL_TINT_LOW" not in text:
    marker = "#define NL_GAMMA 1.18"
    if marker not in text:
        raise SystemExit("Could not locate patched gamma definition for tint insertion")
    text = text.replace(
        marker,
        marker + "\n#define NL_TINT\n#define NL_TINT_LOW vec3(0.42,0.56,0.92)\n#define NL_TINT_HIGH vec3(1.12,0.94,0.78)",
        1,
    )
else:
    text = re.sub(r"^\s*#define NL_TINT_LOW\s+[^\n]+$", "#define NL_TINT_LOW vec3(0.42,0.56,0.92)", text, count=1, flags=re.M)
    text = re.sub(r"^\s*#define NL_TINT_HIGH\s+[^\n]+$", "#define NL_TINT_HIGH vec3(1.12,0.94,0.78)", text, count=1, flags=re.M)

path.write_text(text)
print("Applied EIVORIS BSL-inspired lighting profile.")


# EIVORIS underwater pass: absolute world-space caustics and visible depth fog.
underwater = path.parent / "functions" / "lighting.h"
lighting = underwater.read_text()
pattern = r"void nlUnderwaterLighting\\(inout vec3 light, inout vec3 pos, vec2 lit, vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol\\) \\{.*?\\n\\}"
replacement = r'''void nlUnderwaterLighting(inout vec3 light, inout vec3 pos, vec2 lit, vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol) {
  vec2 p = cPos.xz;
  float w0 = sin(p.x*1.73 + sin(p.y*1.31 + t*0.72)*1.35 + t*0.91);
  float w1 = sin(p.y*1.91 - sin(p.x*1.47 - t*0.61)*1.20 - t*0.83);
  float caustic = pow(max(0.0, 0.5 + 0.5*w0*w1), 3.2);
  float depthMask = 0.25 + 0.75*clamp(lit.y + lit.x*0.45, 0.0, 1.0);
  vec3 causticTint = vec3(0.18, 0.48, 0.62);
  light += vec3_splat(NL_UNDERWATER_BRIGHTNESS*0.55)
         + causticTint*(NL_CAUSTIC_INTENSITY*caustic*depthMask*1.65);
  light *= mix(normalize(horizonCol), vec3_splat(0.48), lit.y*0.72);
  #ifdef NL_UNDERWATER_WAVE
    float distortion = NL_UNDERWATER_WAVE*min(0.075*pos.z,0.72);
    pos.xy += distortion*vec2(
      sin(t*1.17 + p.x*0.63 + p.y*0.31),
      cos(t*0.93 + p.y*0.57 - p.x*0.28)
    );
  #endif
}'''
lighting, count = re.subn(pattern, replacement, lighting, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not patch nlUnderwaterLighting exactly once")
underwater.write_text(lighting)

vertex = Path("upstream/src/materials/RenderChunk/vertex.sc")
vtext = vertex.read_text()
old = "nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, cPos, t, skycol.horizon);"
new = """nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, gPos, t, skycol.horizon);
    fogColor.rgb = mix(fogColor.rgb, NL_UNDERWATER_TINT, 0.58);
    fogColor.a = max(fogColor.a, 0.30 + 0.58*smoothstep(0.04, 0.92, relativeDist));"""
if vtext.count(old) != 1:
    raise SystemExit("Could not locate underwater RenderChunk integration call")
vertex.write_text(vtext.replace(old, new, 1))
print("Applied EIVORIS underwater caustics, tint, depth fog and distortion.")
