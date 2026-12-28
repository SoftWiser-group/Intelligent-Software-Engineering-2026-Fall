#ifndef SPROUT_HARBOR_PORTRAIT_SPEC_INCLUDED
#define SPROUT_HARBOR_PORTRAIT_SPEC_INCLUDED

// Lightweight, texture-free portrait finish. Inputs are linear RGB and normalized WS vectors.
half3 HarborPortraitSpec(half3 color, half3 pigment, half3 normalWS, half3 viewWS,
                        half3 sunWS, half visibility, half rain, half4 roles)
{
    half3 n = normalWS;
    half3 v = viewWS;
    half3 l = sunWS;
    half nv = saturate(dot(n, v));
    half nl = dot(n, l);
    half lit = saturate(visibility);
    half wet = saturate(rain);
    half3 result = color;

    // Wrapped diffuse shapes the cheeks around the key. Ambient skin stays readable.
    half skin = saturate(roles.x);
    half wrap = saturate((nl + .34h) * .746h);
    half sunward = smoothstep(.08h, .80h, wrap) * lerp(.28h, 1.0h, lit);
    half3 skinLight = lerp(half3(.97h, .91h, .90h), half3(1.14h, 1.09h, 1.035h), sunward);
    half warmth = smoothstep(-.58h, -.08h, nl) * (1.0h - smoothstep(.0h, .47h, nl));
    skinLight.r += .085h * warmth;
    result *= lerp(1.0h.xxx, skinLight, skin);

    // Project an upright fibre direction onto the surface. A tilted half vector
    // picks out a different band as the head turns.
    half hair = saturate(roles.y);
    UNITY_BRANCH if (hair > .001h)
    {
        half3 fibre = SafeNormalize(half3(0, 1, 0) - n * n.y + half3(0, 0, .035h));
        half3 h = SafeNormalize(v + l);
        half along = dot(h, fibre);
        half lobe = Pow4(saturate(1.0h - along * along)) * Pow4(saturate(dot(n, h)));
        half hairBand = smoothstep(.025h, .31h, lobe);
        half backlit = smoothstep(.12h, .78h, -dot(v, l)) * smoothstep(-.24h, .63h, -nl);
        half edge = (1.0h - smoothstep(.07h, .43h, nv)) * backlit;
        half gain = (.34h * hairBand * lerp(.12h, 1.0h, lit) + .25h * edge * lit) * (1.0h - .42h * wet);
        half3 fiberTint = lerp(pigment, half3(.64h, .43h, .28h), .16h);
        result += fiberTint * (hair * gain);
    }

    // Cotton: broad grazing sheen with a restrained shadow lift.
    half cotton = saturate(roles.z);
    half grazing = pow(saturate(1.0h - nv), 2.0h);
    half cottonFacing = saturate(0.38h + 0.62h * saturate(nl + 0.2h));
    half cottonSheen = grazing * cottonFacing * 0.18h * (1.0h - 0.38h * wet);
    half cottonFill = (1.0h - lit) * 0.045h;
    result = lerp(result, result * (1.0h + cottonFill), cotton);
    result += pigment * half3(0.83h, 0.72h, 0.55h) * (cotton * cottonSheen);

    // Oiled raincloth: a tight view-dependent reflection follows the turning hat.
    half oil = saturate(roles.w);
    UNITY_BRANCH if (oil > .001h)
    {
        half3 reflected = reflect(-v, n);
        half sunAlign = saturate(dot(reflected, l));
        half oilLobe = pow(sunAlign, 18.0h) * lit * lerp(.85h, .52h, wet);
        half horizon = smoothstep(.05h, .76h, reflected.y);
        half grazingSky = Pow4(1.0h - nv) * lerp(.045h, .066h, wet);
        half skyReflection = grazingSky + horizon * lerp(.012h, .052h, wet) * lerp(.62h, 1.0h, lit);
        result += oil * (pigment * (.19h * oilLobe) + half3(.30h, .45h, .63h) * skyReflection);
    }

    return result;
}

#endif
