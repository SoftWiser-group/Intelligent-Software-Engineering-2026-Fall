#ifndef HARBOR_BORDER_PLANT_WIND
#define HARBOR_BORDER_PLANT_WIND

float _HarborBorderWind;
float _HarborBorderSeconds;

// The first UV stores a branch phase in U and stiffness as a bend weight in V.
// Animate in world metres so turning or resizing a clump never rotates the breeze.
float3 HarborBorderBentPosition(float3 positionOS, float2 bendUV)
{
    float weight = saturate(bendUV.y);
    float time = _HarborBorderSeconds >= 0.0 ? _HarborBorderSeconds : _Time.y;
    float2 pivot = TransformObjectToWorld(float3(0, 0, 0)).xz;
    float spatialPhase = dot(pivot, float2(.39, .21));
    float sway = sin(time * 1.38 + spatialPhase);
    float flutter = sin(time * 4.17 + spatialPhase + bendUV.x * 6.2831853);
    float mainBend = _HarborBorderWind * .075 * sway * weight * (.35 + .65 * weight);
    float leafBend = _HarborBorderWind * .019 * flutter * weight * weight;
    float3 offsetWS = float3(mainBend - .47 * leafBend, -.12 * abs(mainBend), .47 * mainBend + leafBend);
    return positionOS + mul((float3x3)GetWorldToObjectMatrix(), offsetWS);
}
#endif
