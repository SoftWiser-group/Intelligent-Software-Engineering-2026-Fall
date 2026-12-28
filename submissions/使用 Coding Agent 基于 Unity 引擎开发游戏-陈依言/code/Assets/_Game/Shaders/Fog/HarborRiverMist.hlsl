#ifndef SPROUT_HARBOR_RIVER_MIST_INCLUDED
#define SPROUT_HARBOR_RIVER_MIST_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

TEXTURE2D(_HarborMistTexture);
float4x4 _HarborMistViewportToWorld;
float4 _HarborMistOrigins, _HarborMistGrid, _HarborMistAir, _HarborMistLighting;
float4 _HarborMistMin[3], _HarborMistMax[3], _HarborMistShape[3];
float3 _HarborLookHorizon;
float _HarborMistCount, _HarborMistIgnoreShadow, _HarborRainRipple, _HarborStudyClock;

struct HarborMistVaryings
{
    float4 positionCS : SV_POSITION;
    float2 viewportUV : TEXCOORD0;
    float3 originWS : TEXCOORD1;
    float3 rayWS : TEXCOORD2;
};

float2 HarborMistOrientedUV(float2 uv, float topLeft)
{
    return float2(uv.x, lerp(uv.y, 1.0 - uv.y, topLeft));
}

HarborMistVaryings HarborMistVertex(uint id : SV_VertexID)
{
    HarborMistVaryings o;
    o.positionCS = GetFullScreenTriangleVertexPosition(id);
    o.viewportUV = HarborMistOrientedUV(GetFullScreenTriangleTexCoord(id), _HarborMistOrigins.x);

    // Use the non-API viewport projection. Texture origins are handled per attachment.
    float4 worldH = mul(_HarborMistViewportToWorld, float4(o.viewportUV * 2.0 - 1.0, 0, 1));
    float3 onPlane = worldH.xyz / worldH.w;
    float3 eye = GetCameraPositionWS();
    float3 forward = -UNITY_MATRIX_V[2].xyz;
    float3 fromEye = onPlane - eye;
    float depth = dot(fromEye, forward);
    o.originWS = lerp(eye, onPlane - forward * depth, unity_OrthoParams.w);
    o.rayWS = lerp(fromEye / max(depth, 1e-5), forward, unity_OrthoParams.w);
    return o;
}

float HarborMistSurfaceDistance(HarborMistVaryings input, float rayLength)
{
    float2 uv = HarborMistOrientedUV(input.viewportUV, _HarborMistOrigins.y);
    uint2 pixel = (uint2)min(saturate(uv) * _HarborMistGrid.zw, _HarborMistGrid.zw - 1);
    float raw = LoadSceneDepth(pixel);
    float eyeDepth = unity_OrthoParams.w > .5 ? LinearDepthToEyeDepth(raw) : LinearEyeDepth(raw, _ZBufferParams);
    return eyeDepth * rayLength;
}

float2 HarborMistInterval(float3 origin, float3 dir, float surface)
{
    float3 inverseRay = rcp(max(abs(dir), 1e-5)) * (2.0 * step(0.0, dir) - 1.0);
    float first = surface, last = 0;
    [loop] for (int i = 0; i < (int)_HarborMistCount; i++)
    {
        float3 a = (_HarborMistMin[i].xyz - origin) * inverseRay;
        float3 b = (_HarborMistMax[i].xyz - origin) * inverseRay;
        float3 enter = min(a, b);
        float3 leave = max(a, b);
        float begin = max(0, max(enter.x, max(enter.y, enter.z)));
        float end = min(surface, min(leave.x, min(leave.y, leave.z)));
        if (end <= begin) continue;
        first = min(first, begin);
        last = max(last, end);
    }
    return float2(first, last);
}

float HarborMistDensity(float3 position)
{
    float density = 0;
    [loop] for (int i = 0; i < (int)_HarborMistCount; i++)
    {
        float3 lo = _HarborMistMin[i].xyz, hi = _HarborMistMax[i].xyz;
        float3 margin = min(position - lo, hi - position);
        float feather = smoothstep(0, 1, min(margin.x, margin.z) * _HarborMistShape[i].x);
        float withinHeight = step(lo.y, position.y) * smoothstep(0, .30, hi.y - position.y);
        float height = exp2(-_HarborMistShape[i].y * max(0, position.y - lo.y));
        density = max(density, feather * withinHeight * height * _HarborMistShape[i].z);
    }
    float seconds = _HarborStudyClock > 0 ? _HarborStudyClock : _Time.y;
    // Slow world-space variation along the shore avoids a uniform sheet of color.
    float banks = sin(dot(position.xz, float2(.67,.32)) - seconds * .17);
    float drift = .83 + .17 * banks;
    return density * drift * lerp(_HarborMistAir.x, _HarborMistAir.y, saturate(_HarborRainRipple));
}

float HarborMistVisibility(float3 position)
{
    #if defined(MAIN_LIGHT_CALCULATE_SHADOWS)
    if (_HarborMistIgnoreShadow < .5)
    {
        float visible = MainLightRealtimeShadow(TransformWorldToShadowCoord(position));
        return lerp(visible, 1.0, GetMainLightShadowFade(position));
    }
    #endif
    return 1.0;
}

#if defined(HARBOR_MIST_USE_VIBE)
#include "Vibe.hlsl"
#define HarborMistIntegrate HarborMistVibe
#else
#include "Spec.hlsl"
#define HarborMistIntegrate HarborMistSpec
#endif

half4 HarborMistComposite(float2 fog, float3 dir)
{
    float opacity = min(fog.y, _HarborMistAir.z);
    float direct = fog.x * (opacity / max(fog.y, 1e-5));
    const half one = 1.0h;
    half g = _HarborMistAir.w;
    Light sun = GetMainLight();
    half phaseBase = max(.12h, one + g * g - 2.0h * g * dot(dir, sun.direction));
    half phase = min(2.9h, (one - g * g) * rsqrt(phaseBase) / phaseBase);
    half3 ambient = lerp(_HarborMistLighting.rgb, _HarborLookHorizon, .37h);
    half3 key = min(sun.color, 1.6h.xxx) * _HarborMistLighting.w * lerp(1.0h, .56h, _HarborRainRipple);
    return half4(ambient * opacity + key * (phase * direct), opacity);
}

half4 HarborMistFull(HarborMistVaryings input) : SV_Target
{
    float rayLength = max(length(input.rayWS), 1e-5);
    float3 dir = input.rayWS / rayLength;
    float depth = HarborMistSurfaceDistance(input, rayLength);
    float2 range = HarborMistInterval(input.originWS, dir, depth);
    UNITY_BRANCH if (range.y <= range.x) return 0;
    return HarborMistComposite(HarborMistIntegrate(input.originWS, dir, range.x, range.y), dir);
}

half4 HarborMistQuarter(HarborMistVaryings input) : SV_Target
{
    float rayLength = max(length(input.rayWS), 1e-5);
    float3 dir = input.rayWS / rayLength;
    float depth = HarborMistSurfaceDistance(input, rayLength);
    float2 range = HarborMistInterval(input.originWS, dir, depth);
    if (range.y <= range.x) return half4(0, 0, depth, 0);
    return half4(HarborMistIntegrate(input.originWS, dir, range.x, range.y), depth, 0);
}

void HarborMistGather(int2 at, float bilinear, float depth, inout float3 sum)
{
    at = clamp(at, 0, (int2)_HarborMistGrid.xy - 1);
    float3 sampleData = LOAD_TEXTURE2D(_HarborMistTexture, at).rgb;
    float edge = saturate(1.0 - abs(sampleData.z - depth) / max(.23, depth * .012));
    float weight = bilinear * edge * edge;
    sum += float3(sampleData.xy, 1) * weight;
}

half4 HarborMistResolve(HarborMistVaryings input) : SV_Target
{
    float rayLength = max(length(input.rayWS), 1e-5);
    float3 dir = input.rayWS / rayLength;
    float depth = HarborMistSurfaceDistance(input, rayLength);
    float2 range = HarborMistInterval(input.originWS, dir, depth);
    // Opaque foreground outside the actual volume stays identical on every pixel.
    UNITY_BRANCH if (range.y <= range.x) return 0;

    float2 p = HarborMistOrientedUV(input.viewportUV, _HarborMistOrigins.z) * _HarborMistGrid.xy - .5;
    int2 cell = (int2)floor(p);
    float2 f = frac(p), rest = 1 - f;
    float3 sum = 0;
    HarborMistGather(cell, rest.x * rest.y, depth, sum);
    HarborMistGather(cell + int2(1, 0), f.x * rest.y, depth, sum);
    HarborMistGather(cell + int2(0, 1), rest.x * f.y, depth, sum);
    HarborMistGather(cell + int2(1, 1), f.x * f.y, depth, sum);
    float2 integral;
    UNITY_BRANCH if (sum.z > .035)
        integral = sum.xy / sum.z;
    else
        integral = HarborMistIntegrate(input.originWS, dir, range.x, range.y);
    return HarborMistComposite(integral, dir);
}

#endif
