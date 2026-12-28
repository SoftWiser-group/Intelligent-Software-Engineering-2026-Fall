half3 HarborGlazeSpec(half3 baseColor, HarborGlazeLighting i)
{
    half nv = saturate(dot(i.normalWS, i.viewWS));
    half nl = saturate(dot(i.normalWS, i.lightWS));
    half grazing = 1.0h - nv;
    half fresnel = .04h + .96h * Pow4(grazing) * grazing;
    half coat = saturate(i.coverage) * fresnel;
    half roughness = clamp(i.roughness, .15h, .92h);

    half3 reflected = reflect(-i.viewWS, i.normalWS);
    half exponent = clamp(2.0h / (roughness * roughness) - 2.0h, 2.0h, 96.0h);
    half lobe = pow(saturate(dot(reflected, i.lightWS)), exponent) *
                ((exponent + 2.0h) * .15915h) * nl * saturate(i.visibility);
    half3 direct = min(i.daylight, 1.5h.xxx) * (lobe / (1.0h + .48h * lobe));

    // The two environment colors approximate already filtered incident radiance.
    // Broader roughness blends the horizon over a wider angle.
    half width = lerp(.24h, .86h, roughness);
    half sky = smoothstep(-width, width, reflected.y);
    half3 environment = lerp(i.groundColor, i.skyColor, sky) * lerp(1.0h, .40h, saturate(i.shelter));

    return lerp(baseColor, environment + direct, coat);
}
