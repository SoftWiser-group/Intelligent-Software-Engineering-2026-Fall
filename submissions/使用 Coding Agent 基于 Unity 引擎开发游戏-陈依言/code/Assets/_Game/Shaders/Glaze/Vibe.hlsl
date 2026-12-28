half3 HarborGlazeVibe(half3 baseColor, HarborGlazeLighting i)
{
    half3 n = SafeNormalize(i.normalWS);
    half3 v = SafeNormalize(i.viewWS);
    half3 l = SafeNormalize(i.lightWS);
    half ndv = saturate(dot(n, v));

    // The reflected view samples a soft sky/ground environment as the camera moves.
    half3 reflected = reflect(-v, n);
    half skyFacing = smoothstep(-.35h, .55h, reflected.y);
    half3 environment = lerp(i.groundColor, i.skyColor, skyFacing);
    half shelterFill = lerp(1.0h, .78h, i.shelter);
    half fresnel = .035h + .12h * Pow4(1.0h - ndv);

    half3 h = SafeNormalize(v + l);
    half roughness = clamp(i.roughness, .16h, .92h);
    half exponent = lerp(64.0h, 8.0h, roughness);
    half spec = pow(saturate(dot(n, h)), exponent);
    half sunFacing = smoothstep(.02h, .35h, dot(n, l));
    half3 glint = min(i.daylight, 1.5h.xxx) * (spec * sunFacing * i.visibility);
    half3 result = baseColor + environment * (fresnel * shelterFill) +
                   glint * (.10h + .16h * (1.0h - roughness));
    return lerp(baseColor, result, saturate(i.coverage));
}
