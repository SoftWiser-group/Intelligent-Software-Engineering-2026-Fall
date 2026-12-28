half4 HarborShoreVibe(float2 uv, float2 bend, float2 texel, half grazing, half wet)
{
    half rain = saturate(wet);
    float2 centerUV = uv + bend * 0.65;
    float2 blurOffset = texel * lerp(0.75, 2.5, rain);

    half4 center = HarborReadShore(centerUV);
    half4 sideA  = HarborReadShore(centerUV + blurOffset);
    half4 sideB  = HarborReadShore(centerUV - blurOffset);

    half4 reflection = center * 0.58h + (sideA + sideB) * 0.21h;
    half opacity = lerp(0.12h, 0.52h, saturate(grazing * 0.8h + rain * 0.2h));

    half3 riverTint = half3(0.72h, 0.91h, 0.88h);
    return half4(reflection.rgb * riverTint * opacity, reflection.a * opacity);
}
