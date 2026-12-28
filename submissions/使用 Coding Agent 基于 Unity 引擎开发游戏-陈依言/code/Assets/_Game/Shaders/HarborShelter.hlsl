#ifndef SPROUT_HARBOR_SHELTER_INCLUDED
#define SPROUT_HARBOR_SHELTER_INCLUDED

TEXTURE3D(_HarborShelterAtlas);
SAMPLER(sampler_HarborShelterAtlas);
int _HarborShelterCount;
float4 _HarborShelterGrid, _HarborShelterAtlasScale;
float4 _HarborShelterBoundsMin[4], _HarborShelterBoundsMax[4], _HarborShelterTint[4];
float4x4 _HarborShelterWorldToBox[4];
float4 _HarborShelterLocalSize[4];

half3 HarborShelterFill(float3 position, half3 normal, half3 indirect, half3 skyFill, half rain, out half loss)
{
    loss = 0;
    half3 tint = 0;
    [loop] for (int i = 0; i < _HarborShelterCount; i++)
    {
        // Bias away from the surface so a painted wall samples the air outside itself.
        float3 samplePosition = position + normal * .075;
        float4 lo = _HarborShelterBoundsMin[i];
        float3 hi = _HarborShelterBoundsMax[i].xyz;
        UNITY_BRANCH if (lo.w < .5 || any(samplePosition < lo.xyz) || any(samplePosition > hi))
            continue;

        float3 uv = mul(_HarborShelterWorldToBox[i], float4(samplePosition, 1)).xyz;
        float3 inside = min(uv, 1 - uv);
        UNITY_BRANCH if (any(inside < 0))
            continue;

        float3 voxel = uv * _HarborShelterGrid.xyz + .5;
        voxel.x += i * _HarborShelterGrid.w;
        half4 encoded = SAMPLE_TEXTURE3D_LOD(_HarborShelterAtlas, sampler_HarborShelterAtlas,
                                             voxel * _HarborShelterAtlasScale.xyz, 0);
        half3 direction = (encoded.yzw * 255.0h - 128.0h) * (1.0h / 127.0h);
        half edge = smoothstep(0.0h, .11h, min(inside.x, min(inside.y, inside.z)));
        half3 localNormal = SafeNormalize(mul((float3x3)_HarborShelterWorldToBox[i], normal) *
                                         _HarborShelterLocalSize[i].xyz);
        half candidate = saturate(encoded.x + dot(direction, localNormal)) * edge;
        if (candidate > loss)
        {
            loss = candidate;
            tint = _HarborShelterTint[i].rgb;
        }
    }

    // Drive the sheltered bounce from the current sky, so rain and presets still apply.
    half shade = loss * lerp(.68h, .61h, rain);
    half3 bounced = skyFill * tint * (loss * lerp(.205h, .17h, rain));
    return indirect * (1.0h - shade) + bounced;
}

#endif
