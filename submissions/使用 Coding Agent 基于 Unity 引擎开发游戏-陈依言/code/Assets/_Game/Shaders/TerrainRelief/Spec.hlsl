#ifndef HARBOR_GROUND_TERRAIN_RELIEF_SPEC_INCLUDED
#define HARBOR_GROUND_TERRAIN_RELIEF_SPEC_INCLUDED

// Applies a metric height field to the geometric world-space normal using
// screen-space surface derivatives (Mikkelsen, JCGT 2020, §2 and App. A).
float3 HarborGroundNormalSpec(float3 normalWS, float3 positionWS, float heightMetres)
{
    float3 n = normalize(normalWS);
    float3 dpdx = ddx(positionWS);
    float3 dpdy = ddy(positionWS);
    float dhdx = ddx(heightMetres);
    float dhdy = ddy(heightMetres);

    // The determinant is signed: retaining its sign handles mirrored screen
    // frames, while its magnitude handles either winding and tilted surfaces.
    float3 crossDpdyN = cross(dpdy, n);
    float3 crossNDpdx = cross(n, dpdx);
    float determinant = dot(dpdx, crossDpdyN);

    // Relative area guard avoids rejecting small, uniformly scaled pixel
    // footprints while rejecting degenerate projected frames.
    float frameScale = length(dpdx) * length(dpdy);
    if (!all(isfinite(dpdx)) || !all(isfinite(dpdy))
        || !all(isfinite(n)) || !isfinite(dhdx) || !isfinite(dhdy)
        || !isfinite(determinant) || !isfinite(frameScale)
        || frameScale <= 0.0 || abs(determinant) <= frameScale * 1e-6)
    {
        return n;
    }

    float3 surfaceGradient =
        (crossDpdyN * dhdx + crossNDpdx * dhdy) / determinant;
    float gradientLength = length(surfaceGradient);
    if (!all(isfinite(surfaceGradient)) || !isfinite(gradientLength))
        return n;

    const float maxSlope = 0.62;
    if (gradientLength > maxSlope)
        surfaceGradient *= maxSlope / gradientLength;

    float3 perturbed = n - surfaceGradient;
    float perturbedLengthSq = dot(perturbed, perturbed);
    if (!all(isfinite(perturbed)) || !isfinite(perturbedLengthSq)
        || perturbedLengthSq <= 1e-20)
    {
        return n;
    }

    return perturbed * rsqrt(perturbedLengthSq);
}

#endif
