#ifndef SPROUT_HARBOR_WORKSHOP_FINISH_INCLUDED
#define SPROUT_HARBOR_WORKSHOP_FINISH_INCLUDED

half4 HarborWorkshopRoles(half family, half2 metalAndGlass)
{
    return saturate(1.0h - abs(family - half4(1, 2, 3, 4))) *
           (1.0h - step(.01h, metalAndGlass.x + metalAndGlass.y));
}

half3 HarborWorkshopFinish(half3 color, half3 pigment, float3 position, float2 uv,
                           half3 n, half3 v, half3 l, half3 daylight, half4 roles,
                           half grain, half sunVisibility, half rain, half shelter)
{
    half up = smoothstep(-.07h, .72h, n.y);
    half soak = rain * (.36h + .64h * up) * (1.0h - .79h * shelter);
    // Open pores pick up rain. Lime render also takes splash water at the base.
    half patch = smoothstep(.18h, .80h, grain);
    half splash = rain * (1.0h - smoothstep(.08h, .90h, position.y));
    half absorption = soak * (1.12h - .35h * patch) * dot(roles, half4(.23h, .36h, .105h, .22h));
    absorption += splash * roles.z * (.14h + .082h * (1.0h - patch));
    color *= 1.0h - absorption * half3(.81h, 1.03h, 1.19h);

    half3 h = SafeNormalize(v + l);
    half facing = saturate(dot(n, h));
    half edge = Pow4(1.0h - saturate(dot(n, v)));
    half sky = smoothstep(-.21h, .83h, reflect(-v, n).y);
    half skyVisibility = lerp(1.0h, .31h, shelter);
    half3 reflection = lerp(.49h * _HarborLookGroundFill, _HarborLookHorizon, sky) * skyVisibility;

    // Recover the direction along a cut from the existing brush UVs.
    half timber = 0;
    UNITY_BRANCH if (roles.x > .001h)
    {
        float3 alongGrain = ddx(position) * ddy(uv.y) - ddy(position) * ddx(uv.y);
        half3 fibre = SafeNormalize(alongGrain - n * dot(n, alongGrain));
        half stretch = 1.0h - smoothstep(.08h, .63h, abs(dot(fibre, h)));
        timber = facing * facing * stretch * (.12h + .15h * patch + .08h * soak);
    }

    // Fired tile keeps a colored glaze. Wet patches reflect a narrower, cooler lobe.
    half kiln = lerp(.56h, 1.0h, patch);
    half tile = pow(facing, lerp(12.0h, 38.0h, soak)) * (.17h + .23h * soak) * kiln;
    half coat = roles.y * (0.042h + 0.18h * soak) * kiln * (.23h + .51h * sky + .48h * edge);
    half3 glint = daylight * sunVisibility * smoothstep(-.06h, .56h, dot(n, l));
    color += glint * (roles.x * timber * lerp(.34h.xxx, pigment, .52h) +
                     roles.y * tile * lerp(pigment, half3(.80h, .87h, .96h), .37h + .35h * soak));
    color += reflection * (coat + roles.x * (.012h + .053h * edge) * (.56h + .44h * patch));

    half cloth = roles.w * (.055h + .25h * edge) * (1.0h - .32h * soak) * (.73h + .27h * patch);
    color += pigment * lerp(_HarborLookSkyFill, daylight, .31h * sunVisibility) * (cloth * skyVisibility);
    color *= 1.0h + roles.z * (.11h * (grain * 2.0h - 1.0h));
    return color;
}

#endif
