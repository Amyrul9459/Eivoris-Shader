#ifndef WATER_H
#define WATER_H

#include "utils.h"
#include "detection.h"
#include "sky.h"
#include "clouds.h"
#include "noise.h"

// EIVORIS WATER ENGINE 0.3.1
// A coherent multi-direction height field drives vertex displacement and
// the optical surface normal. Adjacent vertices evaluate the same world field.

float eivorisWaterHeight(vec2 p, highp float t) {
  float a = sin(dot(p, vec2(0.82,0.57))*1.10 - t*1.45);
  float b = sin(dot(p, vec2(-0.44,0.90))*1.55 - t*1.92 + 1.7);
  float c = sin(dot(p, vec2(0.96,-0.28))*2.05 - t*2.35 + 3.1);
  float d = sin(dot(p, vec2(-0.73,-0.68))*2.65 - t*2.75 + 0.6);
  float ripples = sin(dot(p, vec2(0.31,0.95))*3.7 - t*3.1);
  return 0.105*(0.38*a + 0.27*b + 0.21*c + 0.14*d) + 0.010*ripples;
}

vec2 eivorisWaterSlope(vec2 p, highp float t) {
  vec2 d0 = vec2(0.82,0.57)*1.10;
  vec2 d1 = vec2(-0.44,0.90)*1.55;
  vec2 d2 = vec2(0.96,-0.28)*2.05;
  vec2 d3 = vec2(-0.73,-0.68)*2.65;
  vec2 d4 = vec2(0.31,0.95)*3.7;
  float a = dot(p,d0)-t*1.45;
  float b = dot(p,d1)-t*1.92+1.7;
  float c = dot(p,d2)-t*2.35+3.1;
  float d = dot(p,d3)-t*2.75+0.6;
  float e = dot(p,d4)-t*3.1;
  return 0.105*(0.38*cos(a)*d0 + 0.27*cos(b)*d1 +
                0.21*cos(c)*d2 + 0.14*cos(d)*d3) +
         0.010*cos(e)*d4;
}

float calculateFresnel(float cosTheta, float f0) {
  float f = 1.0-clamp(abs(cosTheta),0.0,1.0);
  float f2 = f*f;
  return f0+(1.0-f0)*f2*f2*f;
}

vec4 nlWater(
  inout vec4 color, inout vec3 wPos, nl_skycolor skycol, nl_environment env, vec4 COLOR, vec3 viewDir,
  vec3 cPos, vec3 tiledCpos, vec3 gPos, vec3 CAMERA_POS, vec3 light, vec3 torchColor, vec2 lit,
  float fractCposY, float camDist, highp float t
) {
  vec2 worldXZ = gPos.xz;
  float distanceFade = 1.0-smoothstep(26.0,54.0,camDist);
  vec2 slope = eivorisWaterSlope(worldXZ,t);

  vec3 nrm;
  if (fractCposY > 0.0) {
    // Actual vertex-height motion, not only a scrolling normal animation.
    // Shared world-space phase keeps neighboring water vertices coherent.
    wPos.y += eivorisWaterHeight(worldXZ,t)*distanceFade;
    nrm = normalize(vec3(-slope.x*distanceFade,-1.0,-slope.y*distanceFade));
  } else {
    vec2 sideWave = vec2(
      sin(gPos.x*1.7 + gPos.y*0.9 - t*1.1),
      sin(gPos.z*1.5 - gPos.y*0.7 - t*0.95)
    );
    nrm = normalize(vec3(normalize(viewDir.xz)+sideWave*0.12,-0.18));
  }

  float cosR = dot(nrm,viewDir);
  vec3 reflectedDir = viewDir-2.0*cosR*nrm;
  vec3 skyReflectionDir = normalize(vec3(reflectedDir.x,-reflectedDir.y,reflectedDir.z));
  vec3 waterRefl = nlRenderSky(skycol,env,reflectedDir,t,false);

  #ifdef NL_CLOUD_AURORA_REFLECTION
    if (reflectedDir.y < 0.0) {
      vec4 cloudRefl = nlCloudAuroraReflection(skycol,env,reflectedDir,wPos,CAMERA_POS,t);
      waterRefl = mix(waterRefl,cloudRefl.rgb,cloudRefl.a);
    }
  #endif

  float sunAlignment = max(dot(skyReflectionDir,normalize(env.sunDir)),0.0);
  float moonAlignment = max(dot(skyReflectionDir,normalize(env.moonDir)),0.0);
  float daylight = (1.0-env.rainFactor)*smoothstep(-0.20,0.08,env.dayFactor);
  float roughness = 0.17 + 0.10*(1.0-distanceFade);
  float sunCore = pow(sunAlignment,mix(56.0,28.0,roughness));
  float sunBloom = pow(sunAlignment,8.0);
  vec3 sunColor = mix(vec3(1.0,0.52,0.34),vec3(1.0,0.93,0.82),
                      smoothstep(-0.10,0.65,env.dayFactor));
  waterRefl += sunColor*(0.27*sunCore+0.065*sunBloom)*daylight;
  waterRefl += vec3(0.42,0.55,0.82)*pow(moonAlignment,70.0)*
               smoothstep(0.05,0.55,-env.dayFactor)*(1.0-env.rainFactor);

  float waveSpec = pow(max(0.0,dot(normalize(slope+vec2(0.0001)),normalize(viewDir.xz))),5.0);
  waterRefl += vec3(0.18,0.28,0.32)*waveSpec*distanceFade*0.035;
  float torchSpark = pow(max(0.0,dot(skyReflectionDir,
                      normalize(vec3(viewDir.x,0.35,viewDir.z)))),22.0);
  waterRefl += torchColor*NL_TORCHLIGHT_INTENSITY*lit.x*torchSpark*0.055;

  float interfaceBand = exp(-abs(CAMERA_POS.y-gPos.y)*0.72);
  waterRefl += vec3(0.07,0.23,0.27)*interfaceBand*
               (0.18+0.18*sin(t*1.7+gPos.x*0.4+gPos.z*0.35));

  if (!env.end) waterRefl *= 0.06+lit.y*1.08;
  waterRefl *= 1.0-0.68*env.rainFactor;

  float fresnel = calculateFresnel(cosR,0.055);
  float opacity = 1.0-abs(cosR);
  color.rgb *= 0.22*NL_WATER_TINT*(1.0-0.78*fresnel);
  color.a = mix(COLOR.a*NL_WATER_TRANSPARENCY,1.0,opacity*opacity);
  return vec4(waterRefl,fresnel);
}

#endif
