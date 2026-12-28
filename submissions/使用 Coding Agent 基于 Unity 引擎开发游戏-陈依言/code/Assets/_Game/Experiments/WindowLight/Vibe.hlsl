#ifndef SPROUT_HARBOR_WINDOW_LIGHT_VIBE_INCLUDED
#define SPROUT_HARBOR_WINDOW_LIGHT_VIBE_INCLUDED

float WindowPaneVibe(float2 p, float2 barHalfWidth, float2 softness)
{
    float2 fromCenter = abs(p);
    float2 distanceInsidePane = min(fromCenter - saturate(barHalfWidth), 1.0 - fromCenter);

    // Fade into the glass from both the frame and the mullions.
    float2 feather = saturate(distanceInsidePane / max(softness, 1e-6));
    float2 coverage = feather * feather * (3.0 - 2.0 * feather);
    return coverage.x * coverage.y;
}

#endif
