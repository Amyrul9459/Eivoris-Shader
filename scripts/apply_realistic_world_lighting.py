from pathlib import Path
import re

config_path = Path("upstream/src/newb/config.h")
config = config_path.read_text()

# Color/exposure response and physical-light balance for the first EIVORIS
# realistic world-lighting pass. Keep these values mirrored in src/eivoris/config.h.
values = {
    "NL_TONEMAP_TYPE": "4",
    "NL_GAMMA": "1.13",
    "NL_SUNLIGHT_INTENSITY": "3.15",
    "NL_TORCHLIGHT_INTENSITY": "1.20",
    "NL_SHADOW_INTENSITY": "0.72",
    "NL_MIN_LIGHTING_BOOST": "0.70",
    "NL_NETHER_AMBIENT": "vec3(2.35,1.42,1.10)",
    "NL_END_AMBIENT": "vec3(1.65,1.20,2.05)",
    "NL_DAWN_SUNLIGHT_COL": "vec3(1.0,0.48,0.24)",
    "NL_NOON_SUNLIGHT_COL": "vec3(1.0,0.94,0.84)",
    "NL_NIGHT_MOONLIGHT_COL": "vec3(0.19,0.27,0.46)",
    "NL_OVERWORLD_TORCH_COL": "vec3(1.0,0.43,0.13)",
    "NL_UNDERWATER_TORCH_COL": "vec3(1.0,0.48,0.19)",
    "NL_NETHER_TORCH_COL": "vec3(1.0,0.36,0.10)",
    "NL_END_TORCH_COL": "vec3(1.0,0.58,0.27)",
    "NL_MIST_DENSITY": "0.12",
    "NL_CLOUDY_FOG": "0.08",
    "NL_DAWN_ZENITH_COL": "vec3(0.20,0.33,0.52)",
    "NL_DAWN_HORIZON_COL": "vec3(1.35,0.56,0.30)",
    "NL_DAWN_EDGE_COL": "vec3(1.20,0.72,0.46)",
    "NL_DAY_ZENITH_COL": "vec3(0.28,0.52,0.82)",
    "NL_DAY_HORIZON_COL": "vec3(0.90,0.88,0.77)",
    "NL_DAY_EDGE_COL": "vec3(0.95,0.84,0.70)",
    "NL_NIGHT_ZENITH_COL": "vec3(0.010,0.020,0.060)",
    "NL_NIGHT_HORIZON_COL": "vec3(0.020,0.035,0.085)",
    "NL_NIGHT_EDGE_COL": "vec3(0.035,0.055,0.12)",
    "NL_RAIN_ZENITH_COL": "vec3(0.30,0.34,0.40)",
    "NL_RAIN_HORIZON_COL": "vec3(0.52,0.55,0.58)",
}
for key, value in values.items():
    pattern = rf"^\s*#define\s+{key}\s+[^\n]+$"
    config, count = re.subn(pattern, f"#define {key} {value}", config, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f"Expected exactly one #define for {key}, got {count}")

# ACES alone is not enough: keep saturation controlled and bias dark values
# slightly cool while highlights remain warm-neutral.
if "#define NL_TINT_LOW" not in config:
    marker = "#define NL_GAMMA 1.13"
    if marker not in config:
        raise SystemExit("Could not insert EIVORIS color grading macros")
    config = config.replace(
        marker,
        marker
        + "\n#define NL_SATURATION 0.96"
        + "\n#define NL_TINT"
        + "\n#define NL_TINT_LOW vec3(0.52,0.64,0.84)"
        + "\n#define NL_TINT_HIGH vec3(1.06,1.00,0.91)",
        1,
    )
config_path.write_text(config)

# Replace only the Overworld light block inside nlLighting(). The Nether/End
# branches, torch attenuation, game-brightness handling and upstream interfaces
# remain intact.
lighting_path = Path("upstream/src/newb/functions/lighting.h")
lighting = lighting_path.read_text()
function_start = lighting.find("vec3 nlLighting(")
start_marker = "    float nightFactor = step(env.dayFactor, 0.0);"
start = lighting.find(start_marker, function_start)
end_marker = "\n  }\n\n  // torch light"
end = lighting.find(end_marker, start)
if function_start < 0 or start < 0 or end < 0:
    raise SystemExit("Could not isolate the Overworld block in nlLighting()")

world_light_block = r'''    float dayMask = smoothstep(-0.18, 0.18, env.dayFactor);
    float nightIntensity = 1.0 - dayMask;
    nightIntensity *= nightIntensity;

    // Retain NEWB's time-of-day directional attenuation, but fade direct light
    // naturally as the sun approaches/below the horizon.
    float sunLightAttenuation = clamp(
      0.5*(((2.0*step(TIME_OF_DAY, 0.5)-1.0)*
      (wPos.x*cos(NL_SUN_PATH_YAW)+wPos.y*sin(NL_SUN_PATH_YAW))/renderdistance) + 1.0),
      0.0, 1.0
    );
    sunLightAttenuation = mix(1.0, sunLightAttenuation*sunLightAttenuation,
                              1.0-dayMask);
    sunLightAttenuation *= 1.0-0.48*env.rainFactor;

    // Lightmap-driven sun visibility gives the existing shadow map a softer
    // floor without pretending that RenderChunk supplies screen-space GI.
    float shadow = step(0.93, uv1.y);
    shadow = max(
      shadow,
      (1.0-NL_SHADOW_INTENSITY+
       (0.6*NL_SHADOW_INTENSITY*nightIntensity))*lit.y
    );
    shadow *= shade > 0.8 ? 1.0 : 0.8;

    #if defined(NL_CLOUD_SHADOW) && (NL_CLOUD_TYPE == 1 || NL_CLOUD_TYPE == 2)
      vec3 mainLightDir = env.sunDir.y > 0.0 ? env.sunDir : env.moonDir;
      vec3 gPos = wPos + CAMERA_POS;
      float cloudRelativeHeight = gPos.y-187.0;
      vec2 projectionOffset = cloudRelativeHeight*mainLightDir.xz/mainLightDir.y;
      vec2 projectedPos = gPos.xz + projectionOffset;
      float cloudFade = smoothstep(1.0, 0.5, length(0.002*(wPos.xz + projectionOffset)));
      cloudFade *= (1.0-dayMask*dayMask)*clamp(-0.12*(cloudRelativeHeight-7.0), 0.0, 1.0);
      float cmask;
      #if NL_CLOUD_TYPE == 1
        cmask = cloudNoise2D(projectedPos*NL_CLOUD1_SCALE, t, env.rainFactor)*cloudFade;
      #elif NL_CLOUD_TYPE == 2
        projectedPos = NL_CLOUD2_SCALE*(projectedPos + vec2(1.0,0.5)*(t*NL_CLOUD2_VELOCITY));
        cmask = cloudDf(vec3(projectedPos.x,0.5,projectedPos.y),
                        env.rainFactor, NL_CLOUD2_SHAPE)*cloudFade;
      #endif
      shadow *= 0.3 + 0.7*smoothstep(0.6, 0.0, cmask);
    #endif

    vec3 keyTint = sunLightTint(env.dayFactor, env.rainFactor);
    float keyEnergy = mix(0.10, 1.0, dayMask);
    vec3 directLight = (NL_SUNLIGHT_INTENSITY*keyEnergy*
                        shadow*sunLightAttenuation)*keyTint;

    // Approximate hemispherical illumination from the sky: zenith contributes
    // cooler overhead fill, horizon contributes warmer bounced environment.
    float skyAccess = clamp(uv1.y, 0.0, 1.0);
    float skyBlend = pow(skyAccess, 0.72);
    vec3 skyHemisphere = mix(skycol.horizon, skycol.zenith, skyBlend);
    float ambientEnergy = mix(0.14, 0.46, skyAccess);
    vec3 skyAmbient = skyHemisphere*ambientEnergy;

    // A small horizon bounce prevents shaded terrain from becoming flat black.
    vec3 groundBounce = skycol.horizon*
                        (0.035 + 0.075*(1.0-skyAccess));
    float ambientOcclusion = mix(
      0.58, 1.0, smoothstep(0.02, 0.95, skyAccess)
    );
    float faceShade = mix(0.82, 1.0, clamp(shade, 0.0, 1.0));
    light = (directLight + skyAmbient + groundBounce)*
            ambientOcclusion*faceShade;'''
lighting = lighting[:start] + world_light_block + lighting[end:]
lighting = lighting.replace(
    "    light *= 1.25;",
    "    light *= 1.12;",
    1,
)
lighting_path.write_text(lighting)

# Preserve and strengthen the existing underwater pass, now using absolute
# world coordinates passed by the RenderChunk integration.
underwater_pattern = (
    r"void nlUnderwaterLighting\(inout vec3 light, inout vec3 pos, vec2 lit, "
    r"vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol\) "
    r"\{.*?\n\}"
)
underwater_replacement = r'''void nlUnderwaterLighting(inout vec3 light, inout vec3 pos, vec2 lit, vec2 uv1, vec3 tiledCpos, vec3 cPos, highp float t, vec3 horizonCol) {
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
lighting, count = re.subn(underwater_pattern, underwater_replacement, lighting, count=1, flags=re.S)
if count != 1:
    raise SystemExit("Could not patch nlUnderwaterLighting() exactly once")
lighting_path.write_text(lighting)

vertex_path = Path("upstream/src/materials/RenderChunk/vertex.sc")
vertex = vertex_path.read_text()
old_call = "nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, cPos, t, skycol.horizon);"
new_call = """nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, gPos, t, skycol.horizon);
    fogColor.rgb = mix(fogColor.rgb, NL_UNDERWATER_TINT, 0.58);
    fogColor.a = max(fogColor.a, 0.30 + 0.58*smoothstep(0.04, 0.92, relativeDist));"""
if vertex.count(old_call) != 1:
    raise SystemExit("Could not locate the single underwater RenderChunk call")
vertex_path.write_text(vertex.replace(old_call, new_call, 1))

print("Applied EIVORIS realistic world lighting, ACES color grading and underwater integration.")
