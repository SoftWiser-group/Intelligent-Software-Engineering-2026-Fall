#ifndef SPROUT_HARBOR_GLAZE_INCLUDED
#define SPROUT_HARBOR_GLAZE_INCLUDED

struct HarborGlazeLighting
{
    half3 normalWS, viewWS, lightWS;
    half3 daylight, skyColor, groundColor;
    half visibility, shelter, roughness, coverage;
};

float _HarborGlazeMode;

#include "Vibe.hlsl"
#include "Spec.hlsl"

#endif
