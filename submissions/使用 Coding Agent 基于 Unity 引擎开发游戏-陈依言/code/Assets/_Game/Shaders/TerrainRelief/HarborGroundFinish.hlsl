#ifndef HARBOR_GROUND_FINISH_INCLUDED
#define HARBOR_GROUND_FINISH_INCLUDED

#include "Vibe.hlsl"
#include "Spec.hlsl"

TEXTURE2D(_HarborTerrainHeight);
SAMPLER(sampler_HarborTerrainHeight);
float _HarborTerrainRelief;

half3 HarborGroundRoles(half tag)
{
    return saturate(1.0h - abs(tag - half3(5, 6, 7)));
}

half3 HarborGroundFinish(half3 color, float3 positionWS, float2 brushUV, float3 baseNormal,
                         half3 view, half3 key, half3 daylight, half visibility, half3 roles)
{
    // Dirt, stone and cultivated earth use the same footprint and a different height channel.
    half3 wetness = half3(_HarborTrailWetness, _HarborRainRipple, _HarborWetFurrows * _HarborWetDetail);
    half wet = saturate(dot(roles, wetness));
    float3 heights = SAMPLE_TEXTURE2D(_HarborTerrainHeight, sampler_HarborTerrainHeight, brushUV).rgb;
    float heightMetres = dot((heights - 0.5) * float3(.086, .072, .098), roles) * lerp(1.0, .73, wet);

    // Evaluate height derivatives for the entire quad before testing the authored face role.
    float3 detailNormal = baseNormal;
    UNITY_BRANCH if (_HarborTerrainRelief < 1.5)
        detailNormal = HarborGroundNormalVibe(baseNormal, positionWS, heightMetres);
    else
        detailNormal = HarborGroundNormalSpec(baseNormal, positionWS, heightMetres);
    float footprint = max(length(ddx(positionWS)), length(ddy(positionWS)));
    half readable = 1.0h - smoothstep(.024h, .071h, footprint);
    UNITY_BRANCH if (dot(roles, 1.0h.xxx) >= .5h)
    {
        half3 n = normalize(lerp(baseNormal, detailNormal, readable));
        // Preserve the large cel ramp. The shallow relief only modulates the small-scale response.
        half keyShift = clamp(dot(n - baseNormal, key), -.46h, .46h);
        half relief = dot(roles, half3(.67h, .78h, .70h));
        color *= 1.0h + keyShift * relief * (.16h + .84h * visibility);

        // Stone absorbs in grooves and takes a tighter wet highlight than dirt or soft clods.
        half damp = wet * roles.y * lerp(.16h, .035h, saturate(heights.g));
        color *= 1.0h - damp;
        half dryWidth = dot(roles, half3(19.0h, 17.0h, 24.0h));
        half wetTightness = dot(roles, half3(10.0h, 28.0h, 6.0h));
        half3 halfway = SafeNormalize(view + key);
        half gleam = exp2(-(dryWidth + wetTightness * wet) * (1.0h - saturate(dot(n, halfway))));
        half intensity = dot(roles, half3(.019h, .034h, .013h));
        intensity *= lerp(1.0h, 2.65h, wet);
        half horizon = smoothstep(0.0h, .38h, dot(baseNormal, key));
        color += daylight * (intensity * gleam * horizon * visibility);
    }
    return color;
}

#endif
