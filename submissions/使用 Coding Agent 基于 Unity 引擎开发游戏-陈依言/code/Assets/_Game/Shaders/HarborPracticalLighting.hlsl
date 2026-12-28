#ifndef SPROUT_HARBOR_PRACTICAL_LIGHTING
#define SPROUT_HARBOR_PRACTICAL_LIGHTING

float _HarborPracticalMode;

#if defined(_ADDITIONAL_LIGHTS) || USE_CLUSTER_LIGHT_LOOP
half3 HarborPracticalVibe(Light lamp, half3 normal, half3 view, half3 pigment, half gloss)
{
    half wrap = smoothstep(-.65h, .9h, dot(normal, lamp.direction));
    half3 midway = SafeNormalize(view + lamp.direction);
    half shine = pow(saturate(dot(normal, midway)), lerp(8.0h, 28.0h, gloss));
    shine *= lerp(.008h, .075h, gloss);
    half3 specTint = lerp(pigment, half3(1, 1, 1), gloss * .15h);
    return (pigment * wrap + specTint * shine) * lamp.color *
        saturate(lamp.distanceAttenuation) * lamp.shadowAttenuation;
}

half3 HarborPracticalSpec(Light lamp, half3 normal, half3 view, half3 pigment, half gloss)
{
    half facing = saturate(dot(normal, lamp.direction));
    if (facing <= 0) return 0;

    float falloff = lamp.distanceAttenuation;
    half3 radiance = lamp.color * (half)(falloff / (1.0 + .25 * falloff)) * lamp.shadowAttenuation;
    half3 diffuse = pigment * smoothstep(.18h, .55h, facing);

    half3 specular = 0;
    UNITY_BRANCH if (gloss > .01h)
    {
        // Bounded Cook–Torrance highlight. The role controls roughness and weight.
        half3 midway = SafeNormalize(view + lamp.direction);
        half nDotV = max(dot(normal, view), .05h);
        half nDotH = saturate(dot(normal, midway));
        half vDotH = saturate(dot(view, midway));
        half roughness = 1.0h - gloss;
        half alphaSquared = Pow4(roughness);
        half denominator = 1.0h + nDotH * nDotH * (alphaSquared - 1.0h);
        half distribution = alphaSquared / max(.003h, PI * denominator * denominator);
        half k = (roughness + 1.0h) * (roughness + 1.0h) * .125h;
        half geometry = (nDotV * facing) /
            max(.01h, (nDotV * (1.0h - k) + k) * (facing * (1.0h - k) + k));
        half fresnel = .04h + .96h * Pow4(1.0h - vDotH) * (1.0h - vDotH);
        specular = fresnel * min(.34h, distribution * geometry / max(.05h, 4.0h * nDotV * facing)) * gloss;
    }
    return (diffuse + specular) * radiance;
}

half3 HarborPracticalLighting(float3 positionWS, float4 positionCS, half3 normal, half3 pigment, half gloss)
{
    half3 result = 0;
    UNITY_BRANCH if (_HarborPracticalMode > .5 && _HarborNight > .01h)
    {
        InputData inputData = (InputData)0;
        inputData.positionWS = positionWS;
        inputData.normalizedScreenSpaceUV = GetNormalizedScreenSpaceUV(positionCS);
        half3 view = GetWorldSpaceNormalizeViewDir(positionWS);
        uint lightCount = GetAdditionalLightsCount();

        // Only the two spot fixtures use this direct-light path. The sun still
        // comes from GetMainLight and the existing scene lighting profile.
        LIGHT_LOOP_BEGIN(lightCount)
            Light lamp = GetAdditionalLight(lightIndex, inputData.positionWS, half4(1, 1, 1, 1));
            UNITY_BRANCH if (lamp.distanceAttenuation > 0 && lamp.shadowAttenuation > 0)
            {
                UNITY_BRANCH if (_HarborPracticalMode < 1.5)
                    result += HarborPracticalVibe(lamp, normal, view, pigment, gloss);
                else
                    result += HarborPracticalSpec(lamp, normal, view, pigment, gloss);
            }
        LIGHT_LOOP_END
    }
    return result;
}
#endif

#endif
