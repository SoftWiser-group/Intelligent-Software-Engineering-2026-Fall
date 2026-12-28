#ifndef SPROUT_HARBOR_PORTRAIT_VIBE_INCLUDED
#define SPROUT_HARBOR_PORTRAIT_VIBE_INCLUDED

// Soft, material-specific portrait relighting. Colors are linear RGB.
half3 HarborPortraitVibe(half3 color, half3 pigment, half3 normalWS, half3 viewWS,
                         half3 sunWS, half visibility, half rain, half4 roles)
{
    half3 n = normalize(normalWS);
    half3 v = normalize(viewWS);
    half3 l = normalize(sunWS);
    half direct = saturate(visibility) * smoothstep(-0.30h, 0.48h, dot(n, l));
    // Broad sky fill preserves face and fabric detail beneath the awning.
    half sky = saturate(n.y * 0.5h + 0.5h);
    half form = saturate(0.32h + 0.46h * direct + 0.22h * sky);

    half3 skinDeep = pigment * half3(0.78h, 0.68h, 0.65h);
    half3 skinLight = pigment * half3(1.12h, 1.035h, 0.97h)
                    + pigment.g * half3(0.035h, 0.012h, 0.004h);
    half3 skin = lerp(skinDeep, skinLight, smoothstep(0.08h, 0.84h, form));

    half3 hairDeep = pigment * half3(0.68h, 0.72h, 0.82h);
    half3 hairLight = pigment * half3(1.12h, 1.08h, 1.04h);
    half3 hair = lerp(hairDeep, hairLight, smoothstep(0.16h, 0.88h, form));

    half3 clothDeep = pigment * half3(0.72h, 0.79h, 0.82h);
    half3 clothLight = pigment * half3(1.10h, 1.10h, 1.04h);
    half3 cloth = lerp(clothDeep, clothLight, smoothstep(0.10h, 0.86h, form));

    half3 result = color;
    result = lerp(result, skin, saturate(roles.x));
    result = lerp(result, hair, saturate(roles.y));
    result = lerp(result, cloth, saturate(roles.z));

    // Rain reveals a cool, broad glint on the oilcloth rain hat.
    half oilcloth = saturate(roles.w) * saturate(rain);
    half3 oilBase = pigment * half3(0.84h, 0.91h, 1.02h);
    result = lerp(result, max(result, oilBase), oilcloth * 0.32h);
    half3 h = normalize(l + v);
    half glint = pow(saturate(dot(n, h)), 24.0h) * direct * oilcloth;
    result += glint * half3(0.085h, 0.105h, 0.12h);
    return result;
}

#endif
