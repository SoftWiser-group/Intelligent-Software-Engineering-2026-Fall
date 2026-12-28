half4 HarborShoreSpec(float2 uv, float2 bend, float2 texel, half grazing, half wet)
{
    float2 center = uv + bend * lerp(0.88, 1.18, wet);
    float radius = texel.x * lerp(0.60, 1.45, wet);

    half4 reflection =
        HarborReadShore(center) * 0.50h +
        HarborReadShore(center + float2(radius, 0.0)) * 0.25h +
        HarborReadShore(center - float2(radius, 0.0)) * 0.25h;

    half f = 0.0204h + (1.0h - 0.0204h) * pow(saturate(grazing), 5.0h);
    half weight = min(0.48h, (0.22h + 0.74h * f) * lerp(1.0h, 0.76h, wet));

    half3 tint = lerp(half3(1.0h, 1.0h, 1.0h), half3(0.92h, 1.0h, 1.02h), wet);
    reflection.rgb *= tint * weight;
    reflection.a *= weight;
    return reflection;
}
