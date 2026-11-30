#ifndef WATER_H
#define WATER_H

#include "utils.h"
#include "detection.h"
#include "sky.h"
#include "clouds.h"
#include "noise.h"

// EIVORIS WATER ENGINE 0.3.0 — analytic, low-cost vertex displacement
// Independent world-space wave model. NEWB is used only for engine integration.
// The surface field is continuous across adjacent water blocks.

// Five non-symmetric directional wave bands with a small low-frequency swell.
// The second harmonic deepens troughs without introducing a tiled normal map.
// Height and analytic gradient are evaluated together (one phase per band).
float eivorisWave(vec2 p, vec2 direction, float wavelength, float speed,
                  float amplitude, float phase, highp float t, inout vec2 gradient) {
  float k = 6.2831853 / wavelength;
  float theta = k * dot(p, direction) - speed * t + phase;
  float s1 = sin(theta);
  float c1 = cos(theta);
  float s2 = sin(2.0 * theta + 1.5707963);
  float c2 = cos(2.0 * theta + 1.5707963);

  // Slightly sharper trough profile; keep the slope bounded for mobile GPUs.
  float shape = s1 + 0.20 * s2;
  float slope = amplitude * k * (c1 + 0.40 * c2);
  gradient += direction * slope;
  return amplitude * shape;
}

vec3 eivorisWaterField(vec2 p, highp float t) {
  highp float waveTime = t * 2.05;
  vec2 gradient = vec2(0.0);
  float height = 0.0;

  height += eivorisWave(p, normalize(vec2(0.923, 0.385)), 11.7, 0.88, 0.118, 0.37, waveTime, gradient);
  height += eivorisWave(p, normalize(vec2(-0.271, 0.963)), 7.35, 1.17, 0.078, 2.63, waveTime, gradient);
  height += eivorisWave(p, normalize(vec2(0.641, -0.768)), 4.85, 1.53, 0.046, 4.91, waveTime, gradient);
  height += eivorisWave(p, normalize(vec2(-0.887, -0.462)), 3.27, 1.91, 0.025, 1.82, waveTime, gradient);
  height += eivorisWave(p, normalize(vec2(0.183, -0.983)), 2.18, 2.24, 0.012, 5.47, waveTime, gradient);

  // Two broad swells prevent the short wave bands from reading as a regular grid.
  vec2 swellA = normalize(vec2(0.37, 0.93)) * 0.105;
  vec2 swellB = normalize(vec2(-0.91, 0.29)) * 0.073;
  float phaseA = dot(p, swellA) - 0.34 * waveTime + 0.7;
  float phaseB = dot(p, swellB) + 0.27 * waveTime + 2.1;
  height += 0.026 * sin(phaseA) + 0.017 * sin(phaseB);
  gradient += 0.026 * cos(phaseA) * swellA + 0.017 * cos(phaseB) * swellB;

  // Smooth compression limits extreme peaks while retaining deeper troughs.
  float compressed = height / sqrt(1.0 + 2.2 * height * height);
  float derivative = inversesqrt(1.0 + 2.2 * height * height);
  derivative *= derivative * derivative;
  gradient *= derivative;
  return vec3(compressed, gradient);
}

float calculateFresnel(float cosTheta, float f0) {
  float f = 1.0 - clamp(abs(cosTheta), 0.0, 1.0);
  float f2 = f * f;
  return f0 + (1.0 - f0) * f2 * f2 * f;
}

vec4 nlWater(
  inout vec4 color, inout vec3 wPos, nl_skycolor skycol, nl_environment env, vec4 COLOR, vec3 viewDir,
  vec3 cPos, vec3 tiledCpos, vec3 gPos, vec3 CAMERA_POS, vec3 light, vec3 torchColor, vec2 lit,
  float fractCposY, float camDist, highp float t
) {
  vec2 worldXZ = gPos.xz;
  float distanceFade = 1.0 - smoothstep(40.0, 82.0, camDist);

  // Height and slope share one phase evaluation for each wave band.
  vec3 waterField = vec3(0.0);
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      waterField = eivorisWaterField(worldXZ, t);
      wPos.y += waterField.x * distanceFade;
    #endif
  }

  vec3 nrm;
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      vec2 slope = waterField.yz * distanceFade;
      nrm = normalize(vec3(slope.x, -1.0, slope.y));
    #else
      nrm = vec3(0.0, -1.0, 0.0);
    #endif
  } else {
    vec2 sideBump = vec2(
      movingNoise2D(gPos.xz + gPos.yy, NL_WATER_WAVE_SPEED * t, 0.6),
      movingNoise2D(gPos.zx + gPos.yy, NL_WATER_WAVE_SPEED * t + 1.7, 0.6)
    );
    nrm = normalize(vec3(normalize(viewDir.xz) + sideBump * NL_WATER_BUMP * 0.30, -0.12));
  }

  // Reflect sky along the displaced surface normal.
  float cosR = dot(nrm, viewDir);
  vec3 reflectedDir = viewDir - 2.0 * cosR * nrm;
  vec3 skyReflectionDir = normalize(vec3(reflectedDir.x, -reflectedDir.y, reflectedDir.z));
  vec3 waterRefl = nlRenderSky(skycol, env, reflectedDir, t, false);

  #ifdef NL_CLOUD_AURORA_REFLECTION
    if (reflectedDir.y < 0.0) {
      vec4 cloudRefl = nlCloudAuroraReflection(skycol, env, reflectedDir, wPos, CAMERA_POS, t);
      waterRefl = mix(waterRefl, cloudRefl.rgb, cloudRefl.a);
    }
  #endif

  float sunAlignment = max(dot(skyReflectionDir, normalize(env.sunDir)), 0.0);
  // Broad, low-energy specular lobe: soft sun reflection, not a hard white dot.
  float sunDisk = exp(-max(1.0 - sunAlignment, 0.0) * 8.5);
  float sunHalo = exp(-max(1.0 - sunAlignment, 0.0) * 2.8);
  float daylight = (1.0 - env.rainFactor) * smoothstep(-0.20, 0.08, env.dayFactor);
  vec3 sunColor = mix(vec3(1.0, 0.48, 0.30), vec3(1.0, 0.90, 0.78),
                      smoothstep(-0.10, 0.65, env.dayFactor));
  waterRefl += sunColor * (0.17 * sunDisk + 0.055 * sunHalo) * daylight;

  float moonAlignment = max(dot(skyReflectionDir, normalize(env.moonDir)), 0.0);
  float moonGlint = pow(moonAlignment, 120.0) * smoothstep(0.05, 0.55, -env.dayFactor);
  waterRefl += vec3(0.43, 0.56, 0.82) * moonGlint * (1.0 - env.rainFactor);

  float torchSpark = pow(max(0.0, dot(skyReflectionDir, normalize(vec3(viewDir.x, 0.35, viewDir.z)))), 24.0);
  waterRefl += torchColor * NL_TORCHLIGHT_INTENSITY * lit.x * torchSpark * 0.07;

  if (!env.end) waterRefl *= 0.05 + lit.y * 1.14;
  waterRefl *= 1.0 - 0.68 * env.rainFactor;

  float fresnel = calculateFresnel(abs(cosR), 0.075);
  float opacity = 1.0 - abs(cosR);
  color.rgb *= 0.22 * NL_WATER_TINT * (1.0 - 0.78 * fresnel);
  color.a = mix(COLOR.a * NL_WATER_TRANSPARENCY, 1.0, opacity * opacity);
  return vec4(waterRefl, fresnel);
}

#endif
