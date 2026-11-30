#ifndef WATER_H
#define WATER_H

#include "utils.h"
#include "detection.h"
#include "sky.h"
#include "clouds.h"
#include "noise.h"

// EIVORIS WATER ENGINE 0.2.6
// Stable optical wave field. Vertex positions are intentionally not displaced:
// RenderChunk water faces share coarse vertices and displacement tears vertical
// faces into columns. The wave field drives analytic normals instead.

float eivorisWaterField(vec2 p, highp float t) {
  float a = sin(dot(p, vec2(0.82, 0.57))*1.10 - t*1.45);
  float b = sin(dot(p, vec2(-0.44, 0.90))*1.55 - t*1.92 + 1.7);
  float c = sin(dot(p, vec2(0.96, -0.28))*2.05 - t*2.35 + 3.1);
  float d = sin(dot(p, vec2(-0.73, -0.68))*2.65 - t*2.75 + 0.6);
  return 0.38*a + 0.27*b + 0.21*c + 0.14*d;
}

vec2 eivorisWaterGradient(vec2 p, highp float t) {
  vec2 d0=vec2(0.82,0.57)*1.10;
  vec2 d1=vec2(-0.44,0.90)*1.55;
  vec2 d2=vec2(0.96,-0.28)*2.05;
  vec2 d3=vec2(-0.73,-0.68)*2.65;
  float a=dot(p,d0)-t*1.45;
  float b=dot(p,d1)-t*1.92+1.7;
  float c=dot(p,d2)-t*2.35+3.1;
  float d=dot(p,d3)-t*2.75+0.6;
  vec2 g=0.38*cos(a)*d0+0.27*cos(b)*d1+0.21*cos(c)*d2+0.14*cos(d)*d3;
  // Sharpen trough slopes without moving mesh vertices.
  float f=0.38*sin(a)+0.27*sin(b)+0.21*sin(c)+0.14*sin(d);
  float troughBoost=1.0+0.85*smoothstep(0.15,0.85,-f);
  return g*troughBoost;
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
  float distanceFade = 1.0 - smoothstep(30.0, 58.0, camDist);

  // Never displace RenderChunk water vertices. The vanilla mesh is too coarse
  // and shared side/top boundaries produce stretched transparent columns.
  // All wave motion is represented by a continuous world-space normal field.
  vec3 nrm;
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      vec2 slope = eivorisWaterGradient(worldXZ, t) * distanceFade * 0.42;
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
  float sunDisk = pow(sunAlignment, 30.0);
  float sunHalo = pow(sunAlignment, 10.0);
  float daylight = (1.0 - env.rainFactor) * smoothstep(-0.20, 0.08, env.dayFactor);
  vec3 sunColor = mix(vec3(1.0, 0.48, 0.30), vec3(1.0, 0.90, 0.78),
                      smoothstep(-0.10, 0.65, env.dayFactor));
  waterRefl += sunColor * (0.34 * sunDisk + 0.075 * sunHalo) * daylight;

  float moonAlignment = max(dot(skyReflectionDir, normalize(env.moonDir)), 0.0);
  float moonGlint = pow(moonAlignment, 120.0) * smoothstep(0.05, 0.55, -env.dayFactor);
  waterRefl += vec3(0.43, 0.56, 0.82) * moonGlint * (1.0 - env.rainFactor);

  float torchSpark = pow(max(0.0, dot(skyReflectionDir, normalize(vec3(viewDir.x, 0.35, viewDir.z)))), 24.0);
  waterRefl += torchColor * NL_TORCHLIGHT_INTENSITY * lit.x * torchSpark * 0.07;

  if (!env.end) waterRefl *= 0.05 + lit.y * 1.14;
  waterRefl *= 1.0 - 0.68 * env.rainFactor;

  float fresnel = calculateFresnel(cosR, 0.055);
  float opacity = 1.0 - abs(cosR);
  color.rgb *= 0.22 * NL_WATER_TINT * (1.0 - 0.78 * fresnel);
  color.a = mix(COLOR.a * NL_WATER_TRANSPARENCY, 1.0, opacity * opacity);
  return vec4(waterRefl, fresnel);
}

#endif
