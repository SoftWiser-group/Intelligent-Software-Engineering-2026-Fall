#ifndef HARBOR_MIST_SPEC_INCLUDED
#define HARBOR_MIST_SPEC_INCLUDED

// Integrates extinction and sun-lit in-scattering over the host-clipped ray.
// HarborMistDensity returns extinction in inverse metres, including the
// authored weather multiplier.
#define HARBOR_MIST_SEGMENTS 8

float2 HarborMistSpec(float3 origin, float3 direction, float entry, float exit)
{
    float intervalLength = max(exit - entry, 0.0);
    if (intervalLength <= 0.0)
        return float2(0.0, 0.0);

    float segmentLength = intervalLength / (float)HARBOR_MIST_SEGMENTS;
    float transmittance = 1.0;
    float directionalScattering = 0.0;

    [unroll]
    for (int i = 0; i < HARBOR_MIST_SEGMENTS; ++i)
    {
        float distanceAlongRay = entry + ((float)i + 0.5) * segmentLength;
        float3 samplePosition = origin + direction * distanceAlongRay;
        float density = max(HarborMistDensity(samplePosition), 0.0);
        float extinction = density;
        float segmentTransmittance = exp(-extinction * segmentLength);
        float segmentOpacity = 1.0 - segmentTransmittance;

        // Front-to-back integration: only light surviving prior segments reaches
        // this segment. Visibility is queried at the same deterministic midpoint.
        float sunVisibility = saturate(HarborMistVisibility(samplePosition));
        directionalScattering += transmittance * segmentOpacity * sunVisibility;
        transmittance *= segmentTransmittance;
    }

    float opacity = saturate(1.0 - transmittance);
    return float2(min(saturate(directionalScattering), opacity), opacity);
}

#endif
