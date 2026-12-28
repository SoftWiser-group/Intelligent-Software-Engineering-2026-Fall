#ifndef HARBOR_WINTER_SPEC_INCLUDED
#define HARBOR_WINTER_SPEC_INCLUDED

float HarborWinterSpecHash(float2 cell)
{
    float3 p = frac(float3(cell.xyx) * float3(0.1031, 0.1030, 0.0973));
    p += dot(p, p.yzx + 33.33);
    return frac((p.x + p.y) * p.z);
}

float HarborWinterSpecNoise(float2 position)
{
    float2 cell = floor(position);
    float2 t = frac(position);
    t = t * t * (3.0 - 2.0 * t);

    float lower = lerp(HarborWinterSpecHash(cell),
        HarborWinterSpecHash(cell + float2(1.0, 0.0)), t.x);
    float upper = lerp(HarborWinterSpecHash(cell + float2(0.0, 1.0)),
        HarborWinterSpecHash(cell + float2(1.0, 1.0)), t.x);
    return lerp(lower, upper, t.y);
}

half4 HarborWinterSpec(float3 positionWS, half3 normalWS, half role,
    half exposure, half accumulation)
{
    // Defaults describe meadow. Channels are slope onset, full slope,
    // patch threshold, and maximum material coverage.
    float4 deposition = float4(0.45, 0.80, 0.26, 0.93);
    if (role == 2.0h)
        deposition = float4(0.24, 0.62, 0.29, 0.95);
    else if (role == 3.0h)
        deposition = float4(0.40, 0.86, 0.36, 0.72);
    else if (role == 4.0h)
        deposition = float4(0.43, 0.85, 0.49, 0.85);

    // Project onto the ground plane so a change in height alone
    // cannot shift the pattern between adjacent surfaces.
    float2 surface = positionWS.xz;
    float broad = HarborWinterSpecNoise(surface * 0.68);
    float detail = HarborWinterSpecNoise(surface * 1.73 + float2(19.7, 8.3));
    float patch = lerp(broad, detail, 0.35);

    float amount = saturate(accumulation);
    float openness = saturate(exposure);
    float threshold = deposition.z + 0.24 * (1.0 - amount);
    float patchCoverage = smoothstep(threshold - 0.11, threshold + 0.11, patch);
    float uplift = saturate(normalWS.y);
    float slopeCoverage = smoothstep(deposition.x, deposition.y, uplift);
    float coverage = deposition.w * amount * openness * slopeCoverage * patchCoverage;

    float powder = saturate(0.70 * patchCoverage + 0.30 * uplift);
    float3 compressed = float3(0.62, 0.68, 0.75);
    float3 fresh = float3(0.84, 0.87, 0.90);
    return half4(lerp(compressed, fresh, powder), coverage);
}

#endif
