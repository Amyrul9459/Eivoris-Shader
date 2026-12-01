#ifndef WATER_H
#define WATER_H
#include "utils.h"
#include "detection.h"
#include "sky.h"
#include "clouds.h"
#include "noise.h"

/* EIVORIS CINEMATIC REALISM WATER 0.3.0.
 * Bounded four-band world-space displacement with analytic normals.
 */
void eivorisWaterBands(vec2 p, highp float t, out float h, out vec2 grad) {
  vec2 d0 = normalize(vec2(0.91, 0.41)) * 0.82;
  vec2 d1 = normalize(vec2(-0.36, 0.93)) * 1.05;
  vec2 d2 = normalize(vec2(0.57, -0.82)) * 1.31;
  vec2 d3 = normalize(vec2(-0.96, -0.27)) * 1.57;
  float p0 = dot(p, d0) - 0.91*t + 0.4;
  float p1 = dot(p, d1) - 1.19*t + 2.2;
  float p2 = dot(p, d2) - 1.53*t + 4.1;
  float p3 = dot(p, d3) - 1.79*t + 1.3;
  float s0 = sin(p0), s1 = sin(p1), s2 = sin(p2), s3 = sin(p3);
  float field = 0.42*s0 + 0.29*s1 + 0.18*s2 + 0.11*s3;
  vec2 fieldGrad = 0.42*cos(p0)*d0 + 0.29*cos(p1)*d1
                 + 0.18*cos(p2)*d2 + 0.11*cos(p3)*d3;
  float negative = max(-field, 0.0);
  float positive = max(field, 0.0);
  h = -0.34*pow(negative, 4.0) + 0.085*pow(positive, 0.70);
  float derivative = field < 0.0
    ? 1.36*pow(max(negative, 0.0001), 3.0)
    : 0.0595*pow(max(positive, 0.025), -0.30);
  grad = fieldGrad*clamp(derivative, 0.0, 0.48);
}

float calculateFresnel(float cosTheta, float f0) {
  float f = 1.0 - clamp(abs(cosTheta), 0.0, 1.0);
  float f2 = f*f;
  return f0 + (1.0-f0)*f2*f2*f;
}

vec4 nlWater(
  inout vec4 color, inout vec3 wPos, nl_skycolor skycol, nl_environment env, vec4 COLOR, vec3 viewDir,
  vec3 cPos, vec3 tiledCpos, vec3 gPos, vec3 CAMERA_POS, vec3 light, vec3 torchColor, vec2 lit,
  float fractCposY, float camDist, highp float t
) {
  vec2 worldXZ = gPos.xz;
  float distanceFade = 1.0 - smoothstep(28.0, 56.0, camDist);
  float height = 0.0;
  vec2 slope = vec2(0.0);
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      eivorisWaterBands(worldXZ, t, height, slope);
      wPos.y += height*distanceFade;
      slope *= distanceFade;
    #endif
  }
  vec3 nrm;
  if (fractCposY > 0.0) {
    #ifndef NO_WAVE
      nrm = normalize(vec3(slope.x, -1.0, slope.y));
    #else
      nrm = vec3(0.0, -1.0, 0.0);
    #endif
  } else {
    vec2 sideBump = vec2(
      movingNoise2D(gPos.xz + gPos.yy, NL_WATER_WAVE_SPEED*t, 0.6),
      movingNoise2D(gPos.zx + gPos.yy, NL_WATER_WAVE_SPEED*t + 1.7, 0.6)
    );
    nrm = normalize(vec3(normalize(viewDir.xz) + sideBump*NL_WATER_BUMP*0.25, -0.16));
  }
  float facing = clamp(abs(dot(nrm, viewDir)), 0.0, 1.0);
  vec3 reflectedDir = reflect(viewDir, nrm);
  vec3 waterRefl = nlRenderSky(skycol, env, reflectedDir, t, false);
  float sunAlignment = max(dot(reflectedDir, normalize(env.sunDir)), 0.0);
  float sunDisk = pow(sunAlignment, 36.0);
  float sunHalo = pow(sunAlignment, 11.0);
  float daylight = (1.0-env.rainFactor)*smoothstep(-0.20, 0.08, env.dayFactor);
  vec3 sunColor = mix(vec3(1.0,0.48,0.30), vec3(1.0,0.90,0.78),
                      smoothstep(-0.10,0.65,env.dayFactor));
  waterRefl += sunColor*(0.28*sunDisk + 0.055*sunHalo)*daylight;
  float moonAlignment = max(dot(reflectedDir, normalize(env.moonDir)), 0.0);
  float moonGlint = pow(moonAlignment, 96.0)*smoothstep(0.05,0.55,-env.dayFactor);
  waterRefl += vec3(0.34,0.46,0.70)*moonGlint*(1.0-env.rainFactor);
  float torchSpark = pow(max(0.0, dot(reflectedDir,
                       normalize(vec3(viewDir.x,0.35,viewDir.z)))), 28.0);
  waterRefl += torchColor*NL_TORCHLIGHT_INTENSITY*lit.x*torchSpark*0.055;
  if (!env.end) waterRefl *= 0.06 + lit.y*1.08;
  waterRefl *= 1.0 - 0.62*env.rainFactor;
  float fresnel = calculateFresnel(facing, 0.055);
  float grazing = 1.0 - facing;
  vec3 deepTint = NL_WATER_TINT*vec3(0.72,0.91,1.0);
  color.rgb *= mix(deepTint, vec3(1.0), 0.10 + 0.68*fresnel);
  color.a = mix(COLOR.a*NL_WATER_TRANSPARENCY, 1.0, grazing*grazing);
  return vec4(waterRefl, fresnel);
}
#endif
