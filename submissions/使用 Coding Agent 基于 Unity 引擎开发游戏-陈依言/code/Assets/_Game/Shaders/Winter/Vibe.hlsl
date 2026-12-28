#ifndef HARBOR_WINTER_VIBE_INCLUDED
#define HARBOR_WINTER_VIBE_INCLUDED

float HarborWinterVibeNoise(float3 position)
{
    float3 cell = floor(position);
    float3 blend = smoothstep(0.0, 1.0, frac(position));

    // Interpolate between cell corners so flakes form patches anchored to the world.
    float key = dot(cell, float3(1.0, 57.0, 113.0));
    float4 cornerKeys = key + float4(0.0, 1.0, 57.0, 58.0);
    float4 nearValues = frac(sin(cornerKeys * 0.3183099 + 1.7) * 43758.5453);
    float4 farValues = frac(sin((cornerKeys + 113.0) * 0.3183099 + 1.7) * 43758.5453);
    float4 values = lerp(nearValues, farValues, blend.z);
    return lerp(lerp(values.x, values.y, blend.x),
                lerp(values.z, values.w, blend.x), blend.y);
}

half4 HarborWinterVibe(float3 positionWS, half3 normalWS, half role, half exposure, half accumulation)
{
    float3 patchScale = float3(0.75, 0.75, 0.75);
    float2 slopeRange = float2(0.47, 0.86);
    float retention = 0.73;
    float maxOpacity = 0.95;

    if (role < 1.5)
    {
        patchScale = float3(0.55, 0.75, 0.55);
        slopeRange = float2(0.56, 0.9);
        retention = 0.65;
    }
    else if (role < 2.5)
    {
        // Stretch the drifts horizontally so small exposed gaps follow the roof pitch.
        patchScale = float3(0.85, 2.8, 0.85);
        slopeRange = float2(0.34, 0.76);
        retention = 0.78;
    }
    else if (role < 3.5)
    {
        patchScale = float3(1.6, 2.0, 1.6);
        slopeRange = float2(0.42, 0.85);
        retention = 0.66;
        maxOpacity = 0.88;
    }
    else
    {
        patchScale = float3(1.0, 1.8, 1.0);
        slopeRange = float2(0.46, 0.83);
    }

    float3 patchPoint = positionWS * patchScale;
    float drift = HarborWinterVibeNoise(patchPoint);
    float rim = HarborWinterVibeNoise(patchPoint * 3.8 + 13.6);
    float patch = drift * 0.8 + rim * 0.2;
    float up = saturate(normalWS.y);
    float slope = smoothstep(slopeRange.x, slopeRange.y, up + (patch - 0.5) * 0.14);

    // Exposure also defines the edge of cleared paths. Keep that boundary even in deep snow.
    float available = smoothstep(0.08, 0.72, exposure);
    float depth = accumulation * retention * lerp(0.66, 1.0, available);
    float threshold = 1.0 - depth;
    float edge = max(0.055, fwidth(patch));
    float snow = smoothstep(threshold - edge, threshold + edge, patch);
    float coverage = snow * slope * available * smoothstep(0.0, 0.16, accumulation) * maxOpacity;

    float core = smoothstep(threshold, threshold + 0.32, patch);
    half3 blueRim = half3(0.61, 0.73, 0.84);
    half3 softWhite = half3(0.94, 0.96, 0.97);
    half3 pigment = lerp(blueRim, softWhite, saturate(0.28 + core * 0.58 + available * 0.14));
    return half4(pigment, coverage);
}

#endif
