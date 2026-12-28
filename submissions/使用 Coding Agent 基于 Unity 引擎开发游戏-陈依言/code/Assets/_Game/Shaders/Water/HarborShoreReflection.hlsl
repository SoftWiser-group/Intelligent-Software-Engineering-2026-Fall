#ifndef HARBOR_SHORE_REFLECTION_INCLUDED
#define HARBOR_SHORE_REFLECTION_INCLUDED

TEXTURE2D(_HarborShoreMap);
float4x4 _HarborShoreVP;
float4 _HarborShoreGrid; // reciprocal capture size and the plane height
float _HarborShoreReady, _HarborShoreMode;

half4 HarborReadShore(float2 uv)
{
    float2 inside = min(uv, 1.0 - uv) / _HarborShoreGrid.xy;
    half coverage = smoothstep(0.0h, 3.0h, min(inside.x, inside.y));
    return SAMPLE_TEXTURE2D(_HarborShoreMap, sampler_LinearClamp, saturate(uv)) * coverage;
}

#include "ShoreVibe.hlsl"
#include "ShoreSpec.hlsl"

half4 HarborShoreOverlay(float2 worldXZ, half3 view, half3 reflected, half grazing, half wet)
{
    float3 surface = float3(worldXZ.x, _HarborShoreGrid.z, worldXZ.y);
    float4 originClip = mul(_HarborShoreVP, float4(surface, 1));
    if (originClip.w <= .001) return 0;

    float2 uv = .5 + .5 * originClip.xy / originClip.w;
    float3 flatReflection = float3(-view.x, view.y, -view.z);
    // Offset only by the change from a flat mirror so trunks and roofs keep their placement.
    float3 disturbed = surface + .43 * (reflected - flatReflection);
    float4 disturbedClip = mul(_HarborShoreVP, float4(disturbed, 1));
    float2 bend = .5 + .5 * disturbedClip.xy / max(.001, disturbedClip.w) - uv;

    UNITY_BRANCH if (_HarborShoreMode < 1.5)
        return HarborShoreVibe(uv, bend, _HarborShoreGrid.xy, grazing, wet);
    return HarborShoreSpec(uv, bend, _HarborShoreGrid.xy, grazing, wet);
}

#endif
