from pathlib import Path
import re

ROOT = Path("upstream")
config_path = ROOT / "src/newb/config.h"
config = config_path.read_text()

# 0.3.1: reduce harsh exposure while lifting Nether/End ambient floors.
values = {
    "NL_TONEMAP_TYPE": "4",
    "NL_GAMMA": "1.04",
    "NL_SUNLIGHT_INTENSITY": "2.65",
    "NL_TORCHLIGHT_INTENSITY": "1.08",
    "NL_SHADOW_INTENSITY": "0.56",
    "NL_MIN_LIGHTING_BOOST": "0.88",
    "NL_NETHER_AMBIENT": "vec3(3.10,2.05,1.48)",
    "NL_END_AMBIENT": "vec3(1.72,1.48,2.10)",
    "NL_END_ZENITH_COL": "vec3(0.075,0.025,0.16)",
    "NL_END_HORIZON_COL": "vec3(0.28,0.11,0.39)",
    "NL_DAWN_SUNLIGHT_COL": "vec3(1.0,0.56,0.34)",
    "NL_NOON_SUNLIGHT_COL": "vec3(1.0,0.96,0.88)",
    "NL_NIGHT_MOONLIGHT_COL": "vec3(0.27,0.34,0.52)",
    "NL_OVERWORLD_TORCH_COL": "vec3(1.0,0.52,0.22)",
    "NL_UNDERWATER_TORCH_COL": "vec3(1.0,0.56,0.25)",
    "NL_NETHER_TORCH_COL": "vec3(1.0,0.42,0.18)",
    "NL_END_TORCH_COL": "vec3(1.0,0.68,0.38)",
    "NL_MIST_DENSITY": "0.10",
    "NL_CLOUDY_FOG": "0.06",
    "NL_WATER_TRANSPARENCY": "0.66",
    "NL_WATER_BUMP": "0.19",
    "NL_WATER_WAVE_SPEED": "1.18",
    "NL_WATER_TEX_OPACITY": "0.12",
    "NL_UNDERWATER_BRIGHTNESS": "1.10",
    "NL_CAUSTIC_INTENSITY": "2.8",
    "NL_UNDERWATER_WAVE": "0.20",
    "NL_UNDERWATER_STREAKS": "1.0",
    "NL_GLOW_TEX": "1.7",
}
for key, value in values.items():
    pattern = rf"^\s*#define\s+{key}\s+[^\n]+$"
    config, count = re.subn(pattern, f"#define {key} {value}", config, count=1, flags=re.M)
    if count != 1:
        raise SystemExit(f"Expected exactly one #define for {key}, got {count}")

extra = {
    "NL_SATURATION": "0.92",
    "NL_TINT": "",
    "NL_TINT_LOW": "vec3(0.62,0.68,0.82)",
    "NL_TINT_HIGH": "vec3(1.04,1.01,0.96)",
    "NL_NETHER_SKY_ZENITH": "vec3(0.22,0.055,0.035)",
    "NL_NETHER_SKY_HORIZON": "vec3(0.80,0.24,0.075)",
    "NL_END_SKY_ZENITH": "vec3(0.075,0.025,0.16)",
    "NL_END_SKY_HORIZON": "vec3(0.28,0.11,0.39)",
}
for key, value in extra.items():
    if not re.search(rf"^\s*#define\s+{key}\b", config, flags=re.M):
        marker = "#define NL_GAMMA 1.04"
        if marker not in config:
            raise SystemExit("Could not insert 0.3.1 atmosphere macros")
        config = config.replace(marker, marker + f"\n#define {key}" + (f" {value}" if value else ""), 1)
config_path.write_text(config)

# Dimension-specific multi-layer ambient lighting for terrain.
lighting_path = ROOT / "src/newb/functions/lighting.h"
lighting = lighting_path.read_text()
function_start = lighting.find("vec3 nlLighting(")
start = lighting.find("  if (env.nether || env.end) {", function_start)
end = lighting.find("  } else {\n    // overworld lighting", start)
if function_start < 0 or start < 0 or end < 0:
    raise SystemExit("Could not isolate dimension lighting branch")

dimension_block = r'''  if (env.nether || env.end) {
    vec3 dimensionPos = wPos + CAMERA_POS;
    float heightLayer = smoothstep(28.0, 112.0, dimensionPos.y);
    float lowHaze = 0.5 + 0.5*sin(dimensionPos.x*0.021 + dimensionPos.z*0.017 + 0.13*t);
    float highHaze = 0.5 + 0.5*sin(dimensionPos.x*0.008 - dimensionPos.z*0.011 - 0.07*t);

    if (env.nether) {
      // Nether: warm lava bounce, red mid-height haze, cooler soul-air fill.
      float emberLayer = pow(max(0.0, 0.5 + 0.5*sin(
        dimensionPos.x*0.045 + dimensionPos.z*0.031 + 0.30*t)), 3.0);
      float lavaBounce = (1.0-heightLayer)*(0.22 + 0.30*lowHaze);
      vec3 warmBase = NL_NETHER_AMBIENT*mix(0.96, 1.12, gameBrightness);
      vec3 redAtmosphere = vec3(0.52,0.16,0.075)*(0.22 + 0.26*highHaze);
      vec3 lavaFill = vec3(1.15,0.32,0.10)*(lavaBounce + 0.22*emberLayer);
      vec3 soulFill = vec3(0.075,0.17,0.23)*heightLayer*(0.25 + 0.2*lowHaze);
      light = warmBase + redAtmosphere + lavaFill + soulFill;
    } else {
      // End: violet base, teal upper haze, layered drifting chorus-like bands.
      float spectralBand = 0.5 + 0.5*sin(
        dimensionPos.x*0.018 + dimensionPos.z*0.013 + 0.12*t +
        1.2*sin(dimensionPos.z*0.006 - 0.05*t));
      vec3 voidBase = NL_END_AMBIENT*mix(0.95, 1.10, gameBrightness);
      vec3 violetFill = vec3(0.24,0.10,0.42)*(0.28 + 0.20*lowHaze);
      vec3 tealFill = vec3(0.07,0.30,0.34)*heightLayer*(0.22 + 0.26*spectralBand);
      vec3 magentaBand = vec3(0.34,0.055,0.28)*(1.0-heightLayer)*spectralBand*0.22;
      light = voidBase + violetFill + tealFill + magentaBand;
    }

    lum = luminance(light);
    light += skycol.horizon/(0.85+lum);
  }'''
lighting = lighting[:start] + dimension_block + lighting[end+4:]
# Make entity illumination respect the same per-dimension ambient layers.
needle = "    light = env.end ? NL_END_AMBIENT : NL_NETHER_AMBIENT;\n    light *= min(tileLightCol.b, 0.25);"
replacement = """    light = env.end ? NL_END_AMBIENT : NL_NETHER_AMBIENT;
    light *= min(tileLightCol.b, 0.25);
    vec3 entityWorldPos = wPos + CAMERA_POS;
    float entityHeight = smoothstep(24.0, 110.0, entityWorldPos.y);
    if (env.nether) {
      light += vec3(0.46,0.17,0.09)*(0.72 + 0.28*entityHeight);
      light += vec3(0.36,0.075,0.035)*(1.0-entityHeight);
    } else {
      light += mix(vec3(0.22,0.09,0.34), vec3(0.08,0.27,0.31), entityHeight);
    }"""
if lighting.count(needle) != 1:
    raise SystemExit("Could not locate entity dimension ambient block")
lighting = lighting.replace(needle, replacement, 1)

# Underwater refraction is applied in clip space to terrain and actor vertices.
underwater_start = lighting.find("void nlUnderwaterLighting(")
underwater_end = lighting.find("\n}\n\nvec3 nlEntityLighting", underwater_start)
if underwater_start < 0 or underwater_end < 0:
    raise SystemExit("Could not isolate underwater lighting function")
underwater_code = r'''vec2 nlUnderwaterRefraction(vec3 worldPos, highp float t) {
  float a = sin(worldPos.x*0.72 + worldPos.z*0.31 + t*1.12);
  float b = sin(worldPos.z*0.64 - worldPos.x*0.27 - t*0.91);
  float c = sin((worldPos.x+worldPos.z)*0.29 + t*0.48);
  return 0.0019*vec2(a + 0.42*c, b - 0.38*c);
}

void nlUnderwaterLighting(inout vec3 light, inout vec4 clipPos, vec2 lit, vec2 uv1, vec3 tiledCpos, vec3 worldPos, highp float t, vec3 horizonCol) {
  vec2 p = worldPos.xz;
  float causticA = sin(p.x*1.64 + sin(p.y*1.13 + t*0.70)*1.35 + t*0.92);
  float causticB = sin(p.y*1.91 - sin(p.x*1.43 - t*0.62)*1.15 - t*0.81);
  float causticC = sin((p.x+p.y)*0.88 + t*0.54);
  float caustics = pow(max(0.0, 0.5 + 0.5*causticA*causticB), 3.0);
  caustics = 0.72*caustics + 0.28*pow(max(0.0,0.5+0.5*causticC),4.0);
  float depthLight = clamp(0.24 + lit.y*0.68 + lit.x*0.26, 0.0, 1.0);
  vec3 scattering = vec3(0.045,0.19,0.27)*(0.70 + 0.30*depthLight);
  vec3 causticTint = vec3(0.12,0.44,0.58)*NL_CAUSTIC_INTENSITY*caustics*depthLight;
  light += vec3_splat(0.12*NL_UNDERWATER_BRIGHTNESS) + scattering + causticTint;
  light *= mix(normalize(horizonCol), vec3(0.40,0.66,0.76), lit.y*0.70);
  light = mix(light, vec3(dot(light,vec3(0.25,0.55,0.20)))*vec3(0.62,0.82,0.91), 0.13);

  // Vertex-level clip displacement bends underwater geometry like a moving lens.
  #ifdef NL_UNDERWATER_WAVE
    clipPos.xy += nlUnderwaterRefraction(worldPos,t)*clipPos.w*
                  (0.72 + 0.28*(1.0-clamp(lit.y,0.0,1.0)));
  #endif
}'''
lighting = lighting[:underwater_start] + underwater_code + lighting[underwater_end+2:]

lighting_path.write_text(lighting)

# Separate sky palettes and layered atmospheric scattering for Nether and End.
sky_path = ROOT / "src/newb/functions/sky.h"
sky = sky_path.read_text()
marker = """nl_skycolor nlOverworldSkyColors(nl_environment env) {"""
nether_sky = r'''nl_skycolor nlNetherSkyColors() {
  nl_skycolor s;
  s.zenith = NL_NETHER_SKY_ZENITH;
  s.horizon = NL_NETHER_SKY_HORIZON;
  s.horizonEdge = mix(s.horizon, vec3(1.0,0.38,0.12), 0.34);
  return s;
}

'''
# Macro aliases for readable config names.
if marker not in sky:
    raise SystemExit("Could not find Overworld sky-color function")
sky = sky.replace(marker, nether_sky + marker, 1)
sky = sky.replace(
    """  if (env.end) {
    return nlEndSkyColors(env);
  }
  return nlOverworldSkyColors(env);""",
    """  if (env.end) {
    return nlEndSkyColors(env);
  }
  if (env.nether) {
    return nlNetherSkyColors();
  }
  return nlOverworldSkyColors(env);""",
    1,
)
# Add a layered Nether sky renderer before nlRenderSky().
insert_point = "vec3 nlRenderSky(nl_skycolor skycol, nl_environment env, vec3 viewDir, float t, bool isSkyPlane) {"
nether_renderer = r'''vec3 renderNetherSky(nl_skycolor skyCol, vec3 viewDir, float t) {
  float horizonMask = pow(1.0-abs(viewDir.y), 2.0);
  float layer1 = 0.5 + 0.5*sin(viewDir.x*7.0 + viewDir.z*4.0 + 0.12*t);
  float layer2 = 0.5 + 0.5*sin(viewDir.z*13.0 - viewDir.x*5.0 - 0.08*t + 2.0*layer1);
  float smoke = smoothstep(0.32,0.92,layer1*layer2);
  float ember = pow(max(0.0,sin(viewDir.x*19.0 + viewDir.y*8.0 + t*0.33)),12.0);
  vec3 sky = mix(skyCol.zenith,skyCol.horizon,horizonMask*0.78);
  sky = mix(sky,vec3(0.29,0.085,0.055),0.18*smoke);
  sky += vec3(0.34,0.095,0.035)*horizonMask*(0.10+0.14*layer2);
  sky += vec3(0.48,0.16,0.045)*ember*(1.0-horizonMask*0.45);
  return sky;
}

'''
if insert_point not in sky:
    raise SystemExit("Could not find nlRenderSky insertion point")
sky = sky.replace(insert_point, nether_renderer + insert_point, 1)
sky = sky.replace(
    """  if (env.end) {
    sky = renderEndSky(skycol.horizon, skycol.zenith, viewDir, t);
  } else {
    sky = renderOverworldSky(skycol, env, viewDir, isSkyPlane);""",
    """  if (env.end) {
    sky = renderEndSky(skycol.horizon, skycol.zenith, viewDir, t);
  } else if (env.nether) {
    sky = renderNetherSky(skycol, viewDir, t);
  } else {
    sky = renderOverworldSky(skycol, env, viewDir, t, isSkyPlane);""",
    1,
)
# Add multi-layer nebula bands to End sky without extra textures/samplers.
needle = """  sky += 0.25*streaks*spectrum(sin(2.0*viewDir.x*viewDir.y+t));

  return sky;"""
replacement = """  sky += 0.12*streaks*spectrum(sin(2.0*viewDir.x*viewDir.y+t));

  float azimuth = atan2(viewDir.x, viewDir.z);
  float nebulaA = 0.5 + 0.5*sin(3.0*azimuth + 0.34*t + 4.0*viewDir.y);
  float nebulaB = 0.5 + 0.5*sin(7.0*azimuth - 0.21*t + 5.0*nebulaA);
  float nebulaC = 0.5 + 0.5*sin(11.0*azimuth + 0.13*t - 8.0*viewDir.y);
  float curtain = pow(max(0.0,nebulaA*nebulaB),2.0)*(1.0-0.45*abs(viewDir.y));
  float distantVeil = pow(max(0.0,nebulaB*nebulaC),3.0);
  vec3 violetLayer = vec3(0.22,0.075,0.43)*curtain;
  vec3 tealLayer = vec3(0.045,0.25,0.32)*distantVeil;
  vec3 magentaRim = vec3(0.26,0.045,0.24)*pow(nebulaC,4.0);
  sky += violetLayer + tealLayer + magentaRim;
  float horizonBand = exp(-abs(viewDir.y + 0.12 + 0.05*sin(azimuth*2.0+t*0.08))*18.0);
  sky += vec3(0.18,0.08,0.24)*horizonBand*(0.35+0.65*nebulaA);

  return sky;"""
if sky.count(needle) != 1:
    raise SystemExit("Could not add End atmosphere layers")
sky = sky.replace(needle, replacement, 1)
sky_path.write_text(sky)

# RenderChunk fog, clip refraction, and depth-dependent underwater scattering.
chunk_path = ROOT / "src/materials/RenderChunk/vertex.sc"
chunk = chunk_path.read_text()
old = """  if (env.underwater) {
    nlUnderwaterLighting(light, pos.xyz, lit, uv1, tiledCpos, cPos, t, skycol.horizon);
  }"""
new = """  if (env.underwater) {
    nlUnderwaterLighting(light, pos, lit, uv1, tiledCpos, gPos, t, skycol.horizon);
    float underwaterDepth = smoothstep(0.035, 0.82, relativeDist);
    fogColor.rgb = mix(fogColor.rgb, NL_UNDERWATER_TINT*vec3(0.90,1.02,1.08), 0.58);
    fogColor.a = max(fogColor.a, 0.18 + 0.66*underwaterDepth);
  }"""
if chunk.count(old) != 1:
    raise SystemExit("Could not patch RenderChunk underwater hook exactly once")
chunk = chunk.replace(old,new,1)
chunk_path.write_text(chunk)

# Apply the same underwater lens displacement to animated actor/entity meshes.
for material in ("Actor","ActorMultiTexture","ActorGlint"):
    actor_path = ROOT / f"src/materials/{material}/vertex.sc"
    actor = actor_path.read_text()
    anchor = "    nl_skycolor skycol = nlSkyColors(env);"
    if actor.count(anchor) != 1:
        raise SystemExit(f"Could not locate environment block in {material}")
    actor = actor.replace(
        anchor,
        anchor + """
    if (env.underwater) {
      position.xy += nlUnderwaterRefraction(worldPosition + CameraPosition.xyz,
                                             ViewPositionAndTime.w)*position.w;
    }""",
        1,
    )
    fog_anchor = "    fogColor.a = nlRenderFogFade(relativeDist, FogColor.rgb, FogControl.xy);"
    if actor.count(fog_anchor) != 1:
        raise SystemExit(f"Could not locate fog block in {material}")
    actor = actor.replace(
        fog_anchor,
        fog_anchor + """
    if (env.underwater) {
      float underwaterDepth = smoothstep(0.035, 0.82, relativeDist);
      fogColor.rgb = mix(fogColor.rgb, NL_UNDERWATER_TINT*vec3(0.90,1.02,1.08), 0.58);
      fogColor.a = max(fogColor.a, 0.18 + 0.66*underwaterDepth);
    }""",
        1,
    )
    actor_path.write_text(actor)

print("EIVORIS 0.3.1: dimension atmosphere layers, terrain/entity refraction and underwater scattering applied.")
