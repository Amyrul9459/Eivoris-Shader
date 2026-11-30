#ifndef WATER_H
#define WATER_H

#include "utils.h"
#include "detection.h"
#include "sky.h"
#include "clouds.h"
#include "noise.h"

// EIVORIS WATER ENGINE 0.2.5
// Independent world-space wave model. NEWB is used only for engine integration.
// The surface field is continuous across adjacent water blocks.

// EIVORIS 0.2.5 — asymmetric, low-cost world-space displacement.
float eivorisWaterHeight(vec2 p, highp float t) {
  float a = sin(dot(p, normalize(vec2(0.91, 0.41))*0.92) - 1.05*t + 0.4);
  float b = sin(dot(p, normalize(vec2(-0.36, 0.93))*1.18) - 1.42*t + 2.2);
  float c = sin(dot(p, normalize(vec2(0.57, -0.82))*1.48) - 1.85*t + 4.1);
  float d = sin(dot(p, normalize(vec2(-0.96, -0.27))*1.82) - 2.15*t + 1.3);
  float field = 0.40*a + 0.29*b + 0.19*c + 0.12*d;
  float trough = -0.50 * pow(max(-field, 0.0), 5.0);
  float crest  =  0.075 * pow(max(field, 0.0), 0.35);
  return trough + crest;
}

// Analytic derivative avoids four additional height evaluations per vertex.
vec2 eivorisWaterGradient(vec2 p, highp float t) {
  vec2 d0 = normalize(vec2(0.91, 0.41))*0.92;
  vec2 d1 = normalize(vec2(-0.36, 0.93))*1.18;
  vec2 d2 = normalize(vec2(0.57, -0.82))*1.48;
  vec2 d3 = normalize(vec2(-0.96, -0.27))*1.82;
  float p0=dot(p,d0)-1.05*t+0.4, p1=dot(p,d1)-1.42*t+2.2;
  float p2=dot(p,d2)-1.85*t+4.1, p3=dot(p,d3)-2.15*t+1.3;
  float field=0.40*sin(p0)+0.29*sin(p1)+0.19*sin(p2)+0.12*sin(p3);
  vec2 grad=0.40*cos(p0)*d0+0.29*cos(p1)*d1+0.19*cos(p2)*d2+0.12*cos(p3)*d3;
  float scale = field < 0.0
    ? 0.50*5.0*pow(max(-field,0.0001),4.0)
    : min(0.075*0.35*pow(max(field,0.02),-0.65),0.32);
  return grad*scale;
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

  // Actual vertex displacement: the water mesh moves vertically in world space.
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      wPos.y += eivorisWaterHeight(worldXZ, t) * distanceFade;
    #endif
  }

  vec3 nrm;
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      vec2 slope = eivorisWaterGradient(worldXZ, t) * distanceFade;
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
