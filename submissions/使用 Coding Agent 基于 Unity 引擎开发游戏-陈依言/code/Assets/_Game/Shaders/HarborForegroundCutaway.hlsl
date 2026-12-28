#ifndef HARBOR_FOREGROUND_CUTAWAY_INCLUDED
#define HARBOR_FOREGROUND_CUTAWAY_INCLUDED

float4 _HarborCutawayAnchor;

#if defined(HARBOR_CAMERA_CUTAWAY)
half HarborBayer4(float2 pixels)
{
    float2 p = fmod(floor(pixels), 4.0);
    float2 low = fmod(p, 2.0);
    float2 high = floor(p * 0.5);
    float row = 2.0 * abs(low.x - low.y) + low.y;
    float cell = 2.0 * abs(high.x - high.y) + high.y;
    return (row * 4.0 + cell + 0.5) / 16.0;
}

void HarborClipForeground(float3 positionWS, float2 pixels, half fruit)
{
    if (_HarborCutawayAnchor.w < 0.5 || (_HarborCameraOccluder > 1.5 && fruit > 0.5))
        return;

    // View-space units keep the window consistent when the orthographic lens zooms.
    float3 p = TransformWorldToViewDir(positionWS - _HarborCutawayAnchor.xyz, false);
    float3 up = TransformWorldToViewDir(float3(0, 1, 0), false);
    float spine = clamp(dot(p.xy, up.xy) / max(dot(up.xy, up.xy), 0.0001), -0.46, 0.53);
    float3 fromActor = p - up * spine;
    float distanceSquared = dot(fromActor.xy, fromActor.xy);
    UNITY_BRANCH if (distanceSquared >= 0.85 * 0.85 || fromActor.z <= 0.07)
        return;
    float radial = 1.0 - smoothstep(0.52 * 0.52, 0.85 * 0.85, distanceSquared);
    float front = smoothstep(0.07, 0.25, fromActor.z);
    clip(1.0 - radial * front - HarborBayer4(pixels));
}
#endif

#endif
