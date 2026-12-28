// Optional: call after the direct/indirect blend and before outlines.
half3 HarborPlanetVibe(half3 color, half3 pigment, half3 normalWS, half nDotL,
                       half directWeight, half visibility, half grassMask, half accentMask)
{
    half sun = saturate(directWeight * (0.72h + 0.28h * visibility));
    half facingSky = saturate(normalWS.y * 0.5h + 0.5h);
    half3 warm = half3(1.035h, 1.012h, 0.965h);
    half3 cool = lerp(half3(0.985h, 1.005h, 1.025h),
                      half3(0.985h, 1.012h, 1.035h), facingSky);
    color *= lerp(cool, warm, sun);

    half meadowLight = saturate(0.35h + 0.65h * nDotL) * sun;
    color = lerp(color, color * half3(0.985h, 1.035h, 0.975h),
                 saturate(grassMask) * meadowLight * 0.42h);

    half3 warmAccent = color * half3(1.025h, 1.004h, 0.982h);
    color = lerp(color, warmAccent, saturate(accentMask) * (1.0h - sun) * 0.36h);

    half pigmentValue = dot(pigment, half3(0.2126h, 0.7152h, 0.0722h));
    half colorValue = dot(color, half3(0.2126h, 0.7152h, 0.0722h));
    color *= lerp(1.0h, pigmentValue / max(colorValue, 0.001h), 0.12h);
    return color;
}
