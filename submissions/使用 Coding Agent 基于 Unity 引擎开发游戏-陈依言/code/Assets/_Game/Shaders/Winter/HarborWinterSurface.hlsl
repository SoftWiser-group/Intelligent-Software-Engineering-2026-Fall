#ifndef HARBOR_WINTER_SURFACE_INCLUDED
#define HARBOR_WINTER_SURFACE_INCLUDED

#include "Vibe.hlsl"
#include "Spec.hlsl"

float4 _HarborWinterParams, _HarborSnowWorldToUv;
TEXTURE2D(_HarborSnowTracks);
SAMPLER(sampler_HarborSnowTracks);

void HarborWinterSurface(float3 positionWS, half3 normalWS, half3 groundRoles, half contact,
                         inout half3 paint, inout half4 surface)
{
    half accumulation = _HarborWinterParams.y;
    half role = _HarborSnowSurface.x;
    UNITY_BRANCH if (_HarborWinterParams.x < .5h || accumulation <= 0 || role < .5h) return;

    float aboveRoot = positionWS.y - TransformObjectToWorld(float3(0, 0, 0)).y;
    half exposure = smoothstep(_HarborSnowSurface.y, _HarborSnowSurface.y + .13, aboveRoot);
    bool ground = role < 1.5h;
    if (ground)
    {
        half cleared = max(groundRoles.x, groundRoles.z);
        exposure *= (1.0h - cleared) * (1.0h - .60h * groundRoles.y) * (1.0h - .57h * contact);
    }
    else if (role > 2.5h && role < 3.5h)
        exposure *= 1.0h - surface.z;
    exposure *= 1.0h - saturate(surface.x + surface.y);

    half4 snow;
    UNITY_BRANCH if (_HarborWinterParams.x > 1.5h)
        snow = HarborWinterSpec(positionWS, normalWS, role, exposure, accumulation);
    else
        snow = HarborWinterVibe(positionWS, normalWS, role, exposure, accumulation);

    UNITY_BRANCH if (ground && _HarborWinterParams.z > .5h && snow.a > .14h)
    {
        float2 uv = positionWS.xz * _HarborSnowWorldToUv.xy + _HarborSnowWorldToUv.zw;
        half stamp = SAMPLE_TEXTURE2D(_HarborSnowTracks, sampler_HarborSnowTracks, uv).r;
        half pressed = smoothstep(.08h, .72h, stamp);
        half lip = smoothstep(.03h, .23h, stamp) * (1.0h - smoothstep(.28h, .58h, stamp));
        snow.rgb *= 1.0h - pressed * half3(.49h, .42h, .30h);
        snow.rgb += half3(.070h, .078h, .084h) * lip;
    }

    #if defined(UNITY_COLORSPACE_GAMMA)
        snow.rgb = LinearToSRGB(snow.rgb);
    #endif
    paint = lerp(paint, snow.rgb, snow.a);
    surface.w *= 1.0h - snow.a;
}

#endif
