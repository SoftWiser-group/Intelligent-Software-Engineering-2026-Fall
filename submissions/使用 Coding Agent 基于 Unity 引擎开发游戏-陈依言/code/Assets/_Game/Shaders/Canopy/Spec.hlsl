#ifndef SPROUT_HARBOR_CANOPY_SPEC_INCLUDED
#define SPROUT_HARBOR_CANOPY_SPEC_INCLUDED

// One pointed, slightly curved stroke. Inputs are measured in spray cells.
float SpecLeafStroke(float2 offset, float2 axis, float halfLength, float halfWidth, float filterWidth)
{
    float along = dot(offset, axis) / halfLength;
    float across = dot(offset, float2(-axis.y, axis.x));
    float taper = saturate(1.0 - along * along);
    float signedWidth = min(halfWidth * taper - abs(across - 0.014 * taper),
                            halfLength * (1.0 - abs(along)));
    return smoothstep(-filterWidth, filterWidth, signedWidth);
}

float SpecLeafSpray(float2 uv, float pixelSpan)
{
    float2 cell = floor(uv);
    float2 local = frac(uv) - 0.5;
    float3 seed = frac(cell.xyx * float3(0.1031, 0.1030, 0.0973));
    seed += dot(seed, seed.yxz + 33.33);
    float3 random = frac((seed.xxy + seed.yzz) * seed.zyx);

    local -= (random.xy - 0.5) * 0.18;
    float2 rotation = normalize(float2(1.0, (random.z - 0.5) * 1.75));
    local = float2(dot(local, rotation), dot(local, float2(-rotation.y, rotation.x)));
    local *= lerp(0.88, 1.08, random.y);
    float edge = clamp(pixelSpan * 0.42, 0.005, 0.053);

    float left = SpecLeafStroke(local - float2(-0.12, 0.035), float2(-0.80, 0.60), 0.164, 0.049, edge);
    float right = SpecLeafStroke(local - float2(0.105, 0.090), float2(0.72, 0.694), 0.140, 0.045, edge);
    float tip = SpecLeafStroke(local - float2(-0.025, 0.192), float2(-0.15, 0.989), 0.123, 0.037, edge);
    return max(left, max(right * 0.86, tip * smoothstep(0.16, 0.7, random.x)));
}

half3 HarborCrown(float3 posOS, float3 posWS, half3 normalWS, half3 sunDir, half3 viewDir,
                  half3 pigment, half3 currentColor, half shadow, float timeSeconds)
{
    // Intersecting broad waves supply rounded masses and a tangent to light them.
    const float3 axisA = float3(5.3, 2.2, -2.6);
    const float3 axisB = float3(-2.5, 6.2, 3.0);
    const float3 axisC = float3(3.2, -1.8, 5.6);
    float3 phase = float3(dot(posOS, axisA), dot(posOS, axisB), dot(posOS, axisC))
                 + float3(0.7, 1.8, -0.45);
    float3 waves, slopes;
    sincos(phase, waves, slopes);
    float mass = dot(waves, float3(0.42, 0.33, 0.25));
    float3 gradientOS = (axisA * (0.42 * slopes.x) + axisB * (0.33 * slopes.y)
                       + axisC * (0.25 * slopes.z)) * 0.18;

    float3 envelopeOS = (posOS - float3(0.0, 2.48, 0.0)) * float3(0.78, 1.25, 0.80);
    float3 envelopeWS = TransformObjectToWorldNormal(envelopeOS, false);
    envelopeWS *= rsqrt(max(dot(envelopeWS, envelopeWS), 0.001));
    float3 baseNormal = normalize(float3(normalWS) + 0.46 * envelopeWS);
    float3 gradientWS = TransformObjectToWorldNormal(gradientOS, false);
    float3 tangentSlope = gradientWS - baseNormal * dot(baseNormal, gradientWS);
    half3 leafNormal = normalize(baseNormal - 0.75 * tangentSlope);

    // Three fixed object-space projections also cover the tops of folded tufts.
    // Take derivatives before tiling so cell boundaries never erase detail.
    const float cellsPerMeter = 2.7;
    float3 brushSpace = posOS * cellsPerMeter + 0.16 * waves.yzx;
    float3 dx = ddx(brushSpace);
    float3 dy = ddy(brushSpace);
    float3 span = sqrt(max(float3(dot(dx.yz, dx.yz), dot(dx.xz, dx.xz), dot(dx.xy, dx.xy)),
                           float3(dot(dy.yz, dy.yz), dot(dy.xz, dy.xz), dot(dy.xy, dy.xy))));
    float3 detail = 1.0 - smoothstep(0.044, 0.099, span);
    float3 weights = abs(TransformWorldToObjectNormal(normalWS, false));
    weights *= weights;
    weights *= weights;
    weights /= max(weights.x + weights.y + weights.z, 0.0001);
    float3 sprays = float3(SpecLeafSpray(brushSpace.zy + float2(5.7, 1.2), span.x),
                           SpecLeafSpray(brushSpace.xz + float2(2.3, 6.1), span.y),
                           SpecLeafSpray(brushSpace.xy + float2(0.6, 3.8), span.z));
    half stroke = dot(sprays, weights * detail) * smoothstep(-0.59, 0.38, mass);

    half height = smoothstep(1.48, 3.68, posOS.y);
    half sky = saturate(0.50h + 0.50h * leafNormal.y);
    half openSky = 0.62h * height + 0.38h * sky;
    half nl = dot(leafNormal, sunDir) + 0.12h * stroke;
    half facing = smoothstep(-0.12h, 0.42h, nl);
    half direct = facing * saturate(shadow);
    half3 ambient = lerp(half3(0.42h, 0.53h, 0.69h), half3(0.78h, 0.85h, 0.87h), openSky);
    half3 sunlight = lerp(half3(0.98h, 1.03h, 0.88h), half3(1.26h, 1.15h, 0.85h), openSky);
    half3 color = pigment * lerp(ambient, sunlight, direct);
    half seam = 1.0h - smoothstep(-0.59h, -0.22h, (half)mass);
    color *= 1.0h - seam * lerp(0.17h, 0.10h, direct);
    color += pigment * stroke * lerp(half3(0.085h, 0.12h, 0.11h),
                                     half3(0.27h, 0.23h, 0.09h), direct);
    return lerp(color, currentColor, 0.065h);
}

#endif
