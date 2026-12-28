#ifndef HARBOR_WATER_GLINT_SPEC_INCLUDED
#define HARBOR_WATER_GLINT_SPEC_INCLUDED

half HarborWaterGlint(float2 worldXZ, float timeSeconds, float2 pixelFootprint)
{
    const float2 cellSize = float2(0.75, 0.18);
    float2 grid = worldXZ / cellSize;
    grid.x += frac(floor(grid.y) * 0.5);
    float2 cell = floor(grid);
    float2 local = (frac(grid) - 0.5) * cellSize;

    // Stable cell variation sets the width, position and phase of each glint.
    float3 seed = frac(cell.xyx * float3(0.1031, 0.1030, 0.0973));
    seed += dot(seed, seed.yzx + 33.33);
    float3 variation = frac((seed.xxy + seed.yzz) * seed.zyx);
    float pulse = sin(timeSeconds * 0.92 + 6.2831853 * variation.z);
    local -= (variation.xy - 0.5) * float2(0.15, 0.055);
    local.y -= 0.007 * pulse;

    float2 radius = float2(0.085 + 0.10 * variation.z, 0.014 + 0.012 * variation.x);
    float2 ellipse = local / radius;
    float2 pixelRatio = abs(pixelFootprint) / radius;
    float ratio = max(pixelRatio.x, pixelRatio.y);
    float edge = clamp(ratio, 0.035, 0.72);
    float shape = 1.0 - smoothstep(1.0 - edge, 1.0 + edge, dot(ellipse, ellipse));
    float resolved = 1.0 - smoothstep(0.75, 3.5, ratio);

    // Two broad swells pass through the fixed field of small, staggered strokes.
    float swell = sin(dot(worldXZ, float2(1.21, 1.64)) - 0.32 * timeSeconds)
        + 0.64 * sin(dot(worldXZ, float2(-0.69, 2.11)) + 0.23 * timeSeconds);
    float cluster = smoothstep(-0.25, 0.96, swell);
    return (half)(shape * resolved * cluster * (0.78 + 0.22 * pulse));
}

#endif
