#ifndef SPROUT_HARBOR_SCENE_LOOK_INCLUDED
#define SPROUT_HARBOR_SCENE_LOOK_INCLUDED

float4 _HarborLookBand;     // terminator, minimum filter width, Lambert blend, initialized
float3 _HarborLookGroundFill, _HarborLookSkyFill, _HarborLookDaylight, _HarborLookRim;
float4 _HarborLookFinish;   // metal, glass, reflection sharpness, crown relighting
float _HarborLookSaturation;
float4 _HarborLookAccent, _HarborLookMeadow; // RGB fill/gain and its region weight
float3 _HarborLookHorizon, _HarborLookHaze;
float3 _HarborLookWaterDeep, _HarborLookWaterShore, _HarborLookWaterGlint;
float4 _HarborLookWaterShape;
float4 _HarborLookSurfaceLight; // cloud shadow, character fill, wave reflections, material response
float3 _HarborLookSunDirection;
float _HarborLookDetail;
TEXTURE2D(_HarborSurfaceGrain);
SAMPLER(sampler_HarborSurfaceGrain);

half HarborMaterialGrain(float3 world, half3 normalWS, half materialClass)
{
    // Planar mapping is stable in metres. Project walls upright and the meadow from above.
    half3 axis = abs(normalWS);
    float2 uv = axis.y > max(axis.x,axis.z) ? world.xz : float2(axis.x > axis.z ? world.z : world.x, world.y);
    uv *= materialClass > 2.5h ? .34 : .61;
    half3 tile = SAMPLE_TEXTURE2D(_HarborSurfaceGrain, sampler_HarborSurfaceGrain, uv).rgb;
    half variation = materialClass < 1.5h ? tile.r : materialClass < 2.5h ? tile.g : tile.b;
    return 1.0h + (variation * 2.0h - 1.0h) * _HarborLookDetail;
}

half HarborCloudTransmission(float3 world, float seconds)
{
    // Project a low-frequency coverage field along the light so it remains continuous
    // across the meadow, roofs and bodies even when the camera moves.
    float2 projected = world.xz - world.y * _HarborLookSunDirection.xz / max(.22, _HarborLookSunDirection.y);
    float phase = seconds * .045;
    float bank = sin(dot(projected, float2(.38, .19)) + phase);
    bank += .54 * sin(dot(projected, float2(-.20, .45)) - phase * .63 + .7);
    return 1.0h - _HarborLookSurfaceLight.x * smoothstep(-.60, .85, bank);
}

half3 HarborAerialPerspective(half3 color, float viewDepth)
{
    half air = smoothstep(0, 1, (viewDepth - _HarborLookHaze.x) * _HarborLookHaze.y);
    return lerp(color, _HarborLookHorizon, air * _HarborLookHaze.z);
}

half3 HarborSurfaceFinish(half3 color, half3 pigment, half2 role, half3 normalWS,
                          half3 view, half3 sunDirection, half visibility, half enamelCoat)
{
    half2 strength = role * _HarborLookFinish.xy;
    UNITY_BRANCH if (strength.x + strength.y > .001h)
    {
        half3 reflected = reflect(-view, normalWS);
        half sky = smoothstep(-.16h, .46h, reflected.y);
        half3 environment = lerp(.32h * _HarborLookGroundFill, _HarborLookHorizon, sky);
        half fresnel = Pow4(1.0h - saturate(dot(view, normalWS)));
        // A broad environment lobe reads on enamel. A thinner directional glint and
        // grazing reflection distinguish the glass inset from its matte wooden frame.
        half facing = saturate(dot(reflected, sunDirection));
        // The more polished dielectric has a narrower sun lobe than painted metal.
        half sharpness = _HarborLookFinish.z * (1.0h + _HarborLookSurfaceLight.w * (.85h*strength.y - .29h*enamelCoat));
        half lobe = pow(facing, sharpness);
        color += strength.x * (environment * (.14h + .46h * fresnel) * lerp(.40h.xxx, pigment, .48h)
                + _HarborLookDaylight * (.48h * lobe * visibility));
        // On pigmented enamel the glaze reflects the broad sky separately from the dark paint.
        // Keep the lobe visible on the side wall as well as along the sunlit rim.
        half skyBand=smoothstep(-.58h,.38h,reflected.y);
        half coat= strength.x * enamelCoat * (.06h + .17h*skyBand + .30h*fresnel);
        color += coat*lerp(_HarborLookSkyFill,_HarborLookHorizon,.54h);
        color = lerp(color, environment, strength.y * (.21h + .65h * fresnel));
        color += strength.y * _HarborLookDaylight * (.34h * lobe * lobe * visibility);
    }
    return color;
}

#endif
