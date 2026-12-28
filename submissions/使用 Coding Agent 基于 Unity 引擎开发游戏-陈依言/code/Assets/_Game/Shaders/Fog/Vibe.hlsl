#ifndef SPROUT_HARBOR_MIST_VIBE_INCLUDED
#define SPROUT_HARBOR_MIST_VIBE_INCLUDED

// Integrate the shared extinction field along the clipped camera ray.
// Both outputs are weights for the host's lighting composite.
float2 HarborMistVibe(float3 origin, float3 direction, float entry, float exit)
{
    const int SAMPLE_COUNT = 8;
    const float MIST_SCATTER_ALBEDO = 0.78;

    float segmentLength = max(0.0, exit - entry);
    if (segmentLength <= 1e-4)
        return float2(0.0, 0.0);

    float stepLength = segmentLength / SAMPLE_COUNT;
    float transmittance = 1.0;
    float opacity = 0.0;
    float directional = 0.0;

    [unroll]
    for (int i = 0; i < SAMPLE_COUNT; ++i)
    {
        float distanceAlongRay = entry + (i + 0.5) * stepLength;
        float3 positionWS = origin + direction * distanceAlongRay;
        float extinction = max(0.0, HarborMistDensity(positionWS));
        float sampleOpacity = 1.0 - exp(-extinction * stepLength);

        // Beer-Lambert front-to-back integration keeps near mist dominant.
        float attenuatedSample = transmittance * sampleOpacity;
        opacity += attenuatedSample;
        float visibility = saturate(HarborMistVisibility(positionWS));
        directional += attenuatedSample * visibility * MIST_SCATTER_ALBEDO;
        transmittance *= 1.0 - sampleOpacity;
    }

    opacity = saturate(opacity);
    directional = min(saturate(directional), opacity);
    return float2(directional, opacity);
}

#endif