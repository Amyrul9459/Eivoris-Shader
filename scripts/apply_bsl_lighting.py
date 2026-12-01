from pathlib import Path
import re

# Run from repository root after NEWB X Legacy is checked out in ./upstream.
root = Path("upstream")
config_path = root / "src/newb/config.h"
if not config_path.is_file():
    raise SystemExit("Missing upstream/src/newb/config.h")

lighting_path = root / "src/newb/functions/lighting.h"
lighting = lighting_path.read_text(encoding="utf-8")
pattern = (
    r"void nlUnderwaterLighting\(inout vec3 light, inout vec3 pos, vec2 lit, "
    r"vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol\) \{.*?\n\}"
)
replacement = "\n".join([
    "void nlUnderwaterLighting(inout vec3 light, inout vec3 pos, vec2 lit, vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol) {",
    "  vec2 p = cPos.xz;",
    "  float a = sin(p.x*1.61 + sin(p.y*1.27 + t*0.68)*1.20 + t*0.83);",
    "  float b = sin(p.y*1.79 - sin(p.x*1.39 - t*0.57)*1.10 - t*0.76);",
    "  float caustic = pow(max(0.0, 0.5 + 0.5*a*b), 3.0);",
    "  float depthMask = 0.28 + 0.72*clamp(lit.y + lit.x*0.40, 0.0, 1.0);",
    "  vec3 causticTint = vec3(0.16, 0.43, 0.57);",
    "  light += vec3_splat(NL_UNDERWATER_BRIGHTNESS*0.48) + causticTint*(NL_CAUSTIC_INTENSITY*caustic*depthMask*1.35);",
    "  light *= mix(normalize(horizonCol), vec3_splat(0.46), lit.y*0.68);",
    "  #ifdef NL_UNDERWATER_WAVE",
    "    float distortion = NL_UNDERWATER_WAVE*min(0.065*pos.z,0.62);",
    "    pos.xy += distortion*vec2(sin(t*1.08 + p.x*0.59 + p.y*0.29), cos(t*0.87 + p.y*0.53 - p.x*0.25));",
    "  #endif",
    "}"
])
lighting, count = re.subn(pattern, lambda _: replacement, lighting, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Upstream underwater-lighting signature changed; review integration.")
lighting_path.write_text(lighting, encoding="utf-8")

vertex_path = root / "src/materials/RenderChunk/vertex.sc"
vertex = vertex_path.read_text(encoding="utf-8")
old = "nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, cPos, t, skycol.horizon);"
new = (
    "nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, gPos, t, skycol.horizon);\n"
    "    fogColor.rgb = mix(fogColor.rgb, NL_UNDERWATER_TINT, 0.52);\n"
    "    fogColor.a = max(fogColor.a, 0.28 + 0.56*smoothstep(0.04, 0.92, relativeDist));"
)
if vertex.count(old) != 1:
    raise SystemExit("Expected unique RenderChunk underwater call was not found.")
vertex_path.write_text(vertex.replace(old, new, 1), encoding="utf-8")
print("EIVORIS underwater integration applied.")
