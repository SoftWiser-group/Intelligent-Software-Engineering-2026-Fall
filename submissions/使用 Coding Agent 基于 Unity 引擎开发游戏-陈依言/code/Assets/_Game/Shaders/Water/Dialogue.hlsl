#ifndef HARBOR_WATER_DIALOGUE_INCLUDED
#define HARBOR_WATER_DIALOGUE_INCLUDED

float3 HarborDialogueSeed(float2 cell)
{
    float3 h = frac(cell.xyx * float3(0.1031, 0.1030, 0.0973));
    h += dot(h, h.yxz + 33.33);
    return frac((h.xxy + h.yzz) * h.zyx);
}

// One tapered brush mark. Integrate the strip between its two edges so that
// a thin mark loses energy smoothly as its width falls below one pixel.
float HarborDialogueMark(float2 p, float lengthX, float widthY, float2 footprint)
{
    float end = saturate(abs(p.x) / lengthX);
    p.y -= widthY * (0.75 * end * end - 0.20);
    float taper = 1.0 - end * end;
    float width = widthY * taper;
    float aaY = max(footprint.y + (2.0 * widthY / lengthX) * footprint.x, 0.0001);
    float across = saturate(0.5 + (p.y + width) / aaY)
                 - saturate(0.5 + (p.y - width) / aaY);
    return across;
}

half HarborWaterGlint(float2 worldXZ, float timeSeconds, float2 pixelFootprint)
{
    float2 uv = float2(worldXZ.x - 0.28 * worldXZ.y, worldXZ.y) / float2(1.16, 0.72);
    float2 cell = floor(uv);
    float3 seed = HarborDialogueSeed(cell);
    float phase = timeSeconds * (1.18 + 0.58 * seed.z) + 6.2831853 * seed.x;
    float wave = sin(phase);
    float pulse = smoothstep(-0.84, 0.91, wave);

    float2 p = (frac(uv) - 0.5) * float2(1.16, 0.72);
    p -= (seed.xy - 0.5) * float2(0.47, 0.36);
    p.x -= 0.023 * wave;
    p.x *= seed.x < 0.5 ? -1.0 : 1.0;
    float slope = (seed.y - 0.5) * 0.19;
    p.y -= slope * p.x;
    float2 fp = abs(pixelFootprint);
    fp.x += 0.28 * fp.y;
    fp.y += abs(slope) * fp.x;

    float scale = 0.74 + 0.43 * seed.z;
    p /= scale;
    fp /= scale;
    float main = HarborDialogueMark(p, 0.120 + 0.029 * pulse, 0.020, fp);
    float upper = HarborDialogueMark(p - float2(0.104, 0.056 + 0.032 * seed.x), 0.081, 0.011, fp);
    float lower = HarborDialogueMark(p + float2(0.103 + 0.043 * seed.y, 0.045), 0.054, 0.012, fp);
    float cluster = main + upper * (0.58 + 0.34 * pulse) + lower * (0.92 - 0.38 * seed.y);

    float distant = 1.0 - smoothstep(0.09, 0.30, max(fp.x, fp.y));
    return (half)saturate(cluster * (0.11 + 0.89 * pulse) * distant);
}

#endif
