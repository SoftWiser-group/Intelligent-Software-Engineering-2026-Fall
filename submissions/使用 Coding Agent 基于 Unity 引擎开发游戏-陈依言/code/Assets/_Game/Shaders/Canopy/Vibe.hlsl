#ifndef SPROUT_HARBOR_VIBE_CANOPY_INCLUDED
#define SPROUT_HARBOR_VIBE_CANOPY_INCLUDED

// A curved, tapered dab. Along and across are measured in stamp-cell units.
float VibeLeafDab(float2 p, float2 axis, float halfLength, float halfWidth, float bend, float aa)
{
    float along = dot(p, axis) / halfLength;
    float across = dot(p, float2(-axis.y, axis.x));
    float belly = 1.0 - along * along;
    float edge = halfWidth * belly - abs(across - bend * saturate(belly));
    return smoothstep(-aa, aa, edge);
}

half3 HarborCrown(float3 posOS, float3 posWS, half3 normalWS, half3 sunDir,
                  half3 viewDir, half3 pigment, half3 currentColor, half shadow, float timeSeconds)
{
    // Let the wash cross the joins between neighbouring balls of vertex paint.
    float3 p = posOS;
    float pool = sin(dot(p, float3(3.8, 2.6, 1.3)) + 0.62 * sin(3.4 * p.z))
               + 0.70 * sin(dot(p, float3(-2.1, 3.3, 4.7)))
               + 0.32 * sin(dot(p, float3(6.0, -5.4, 2.2)));
    half incidence = dot(normalWS, sunDir);
    half openSky = saturate(normalWS.y * 0.45h + 0.55h);
    half light = 0.54h * incidence + 0.18h * openSky + 0.26h * pool;
    half sun = saturate(shadow);
    half wash = smoothstep(-0.17h, 0.14h, light);
    half topWash = smoothstep(0.48h, 0.64h, light) * sun;
    half3 deep = pigment * half3(0.51h, 0.64h, 0.71h);
    half3 middle = pigment * half3(0.94h, 0.99h, 0.86h);
    half3 paper = pigment * half3(1.12h, 1.095h, 0.92h);
    paper.r += 0.085h * pigment.g;
    half3 paint = lerp(deep, middle, wash * lerp(0.30h, 1.0h, sun));
    paint = lerp(paint, paper, topWash * 0.84h);

    // Project sprigs from the lower crown onto the upper hemisphere, including the apex.
    float3 fromBough = p - float3(0.0, 1.30, 0.0);
    float2 uv = 4.30 * fromBough.xz / max(0.35, length(fromBough) + fromBough.y);
    uv += 0.92 * p.xz;
    uv += 0.15 * sin(float2(2.4 * uv.y, 1.7 * uv.x));
    float footprint = max(length(ddx(uv)), length(ddy(uv)));
    float detail = 1.0 - smoothstep(0.045, 0.135, footprint);
    float aa = clamp(0.54 * footprint, 0.006, 0.08);

    float row = floor(uv.y);
    uv.x += frac(row * 0.5);
    float2 cell = floor(uv);
    float3 seed = frac(float3(cell.x, cell.y, cell.x) * float3(0.1031, 0.1030, 0.0973));
    seed += dot(seed, seed.yzx + 33.33);
    float3 pick = frac((seed.xxy + seed.yzz) * seed.zyx);
    float2 local = frac(uv) - 0.5 - (pick.xy - 0.5) * 0.14;
    local.x *= pick.z < 0.5 ? -1.0 : 1.0;
    local.y += (pick.x - 0.5) * local.x * 0.90;
    // Three impressions form one sprig, with open paper between sprigs.
    float first = VibeLeafDab(local - float2(-0.095, 0.045), float2(-0.81, 0.59), 0.161, 0.048, 0.023, aa);
    float tip   = VibeLeafDab(local - float2( 0.067, 0.108), float2( 0.43, 0.90), 0.151, 0.051,-0.020, aa);
    float third = VibeLeafDab(local - float2( 0.133,-0.035), float2( 0.91, 0.41), 0.115, 0.040, 0.015, aa);
    float sprig = max(first, max(tip, third * smoothstep(0.21, 0.48, pick.y)));
    half3 freshLeaf = paint * half3(1.15h, 1.14h, 1.08h) + pigment.g * half3(0.055h, 0.015h, 0.0h);
    half3 foldedLeaf = paint * half3(0.75h, 0.83h, 0.86h);
    half fresh = smoothstep(-0.30h, 0.32h, light + 0.63h * (pick.x - 0.58h)) * lerp(0.29h, 1.0h, sun);
    return lerp(paint, lerp(foldedLeaf, freshLeaf, fresh), sprig * detail);
}

#endif
