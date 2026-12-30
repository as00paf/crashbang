// The GT's bare metal and painted steel (CB-15). The engine's PBR surface, but what it mirrors is drawn here instead of taken from the sky:
// our skies are one flat colour, and metal that mirrors one colour looks like grey card. Drawn: the snow around the GT, a dark line of
// trees at the horizon, the sky, brightest low down. Their light is the scene's own (sky, sun, floodlights where the GT is), so one
// material serves the day, the night and the Garage. The rest (sun, lights, shadows, fog) is the engine's lighting.glsl.
// Only for static meshes without pictures: no skin, no textures.

#type vertex
#version 330 core
layout (location=0) in vec3 aPos;
layout (location=2) in vec3 aNormal;

out vec3 fWorldPos;
out vec3 fNormal;
out float fViewDepth;

uniform mat4 transformationMatrix;
uniform mat4 projectionMatrix;
uniform mat4 viewMatrix;

void main()
{
    vec4 world = transformationMatrix * vec4(aPos, 1.0);
    vec4 view = viewMatrix * world;
    fWorldPos = world.xyz;
    fNormal = normalize(vec3(transformationMatrix * vec4(aNormal, 0.0)));
    fViewDepth = -view.z;
    gl_Position = projectionMatrix * view;
}

#type fragment
#version 330 core

in vec3 fWorldPos;
in vec3 fNormal;
in float fViewDepth;

uniform vec4 uBaseColor;
uniform float u_BaseColorFactor;
uniform float u_MetallicFactor;
uniform float u_RoughnessFactor;
uniform vec3 u_EmissiveFactor;

#include "engine:Shaders/fog.glsl"
#include "engine:Shaders/lighting.glsl"

out vec4 color;

// What a mirror at this place shows in direction R; `snow` is the light the snow around it gives back,
// `blur` how much R.y changes in a pixel: a thin edge would show the trees as black specks.
vec3 surroundings(vec3 R, float roughness, float blur, vec3 snow)
{
    vec3 sky = uEnvEnabled == 1 ? iblSpecularRadiance(vec3(0.0, 1.0, 0.0), 1.0) : uAmbientLight;
    float soft = 0.02 + 0.6 * roughness + 2.0 * blur;
    float turn = atan(R.z, R.x);
    float trees = 0.24 + 0.05 * sin(turn * 5.0) + 0.04 * sin(turn * 13.0 + 1.0);
    vec3 above = sky * mix(1.9, 0.35, smoothstep(0.1, 0.95, R.y));
    vec3 below = snow * mix(1.15, 0.15, smoothstep(0.0, 0.85, -R.y));      // straight below, the GT's own shadow
    vec3 forest = (sky + snow) * 0.035;
    vec3 seen = mix(forest, above, smoothstep(trees - soft * 0.5, trees + soft * 0.5, R.y));
    return mix(below, seen, smoothstep(-soft * 0.5, soft * 0.5, R.y));
}

// The floodlights on the snow around this place, without their shadows: the metal sits in the rider's own, but the snow it mirrors does not.
vec3 floodlit(vec3 at, vec3 white)
{
    vec3 up = vec3(0.0, 1.0, 0.0);
    vec3 sum = vec3(0.0);
    for (int n = 0; n < uObjLightCount && n < MAX_LIGHTS_PER_OBJECT; ++n) {
        int i = uObjLights[n];
        if (i < 0 || i >= uLightCount) continue;
        Light l = uLights[i];
        vec3 to = l.positionRange.xyz - at;
        float d = length(to);
        vec3 L = to / max(d, 0.001);
        float cone = l.colorType.w < 0.5 ? 1.0 : coneFalloff(L, l.directionCos.xyz, l.directionCos.w, l.attenuation.w);
        sum += l.colorType.rgb * max(dot(up, L), 0.0) * max(cone, 0.0) / (l.attenuation.x + l.attenuation.y * d + l.attenuation.z * d * d);
    }
    return sum * white / PI;
}

void main()
{
    vec3 N = normalize(fNormal);
    vec3 V = normalize(uCameraPos - fWorldPos);
    if (dot(N, V) < 0.0) N = -N;        // the inside of the mesh, through a hairline gap between two triangles: black specks
    vec3 albedo = uBaseColor.rgb * u_BaseColorFactor;
    float roughness = u_RoughnessFactor;
    float metallic = u_MetallicFactor;
    vec3 F0 = mix(vec3(0.04), albedo, metallic);

    vec3 lit = sunLighting(fWorldPos, fViewDepth, N, V, N, F0, albedo, roughness, metallic)
        + localLighting(fWorldPos, N, V, N, F0, albedo, roughness, metallic);

    vec3 white = vec3(0.85, 0.88, 0.92);
    vec3 snow = white * (uAmbientLight + uSunColor * max(normalize(-uSunDirection).y, 0.0) / PI)
        + floodlit(fWorldPos, white);

    vec3 R = reflect(-V, N);
    float NdotV = max(dot(N, V), 0.0);
    vec3 F = fresnelSchlickRoughness(NdotV, F0, roughness);
    vec2 ab = uEnvEnabled == 1 ? texture(uEnvBrdfLut, vec2(NdotV, roughness)).rg : vec2(1.0, 0.0);
    vec3 skyLight = uEnvEnabled == 1 ? iblIrradiance(N) / PI * uEnvSkyLight : vec3(0.0);
    vec3 ambient = (vec3(1.0) - F) * (1.0 - metallic) * albedo * (uAmbientLight + skyLight)
        + surroundings(R, roughness, fwidth(R.y), snow) * (F0 * ab.x + ab.y);

    vec3 display = toneMap(lit + ambient + u_EmissiveFactor);
    color = vec4(applyFog(display, uCameraPos, fWorldPos), 1.0);
}
