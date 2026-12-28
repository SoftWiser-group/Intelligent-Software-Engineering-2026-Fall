#ifndef SPROUT_HARBOR_TERRAIN_RELIEF_VIBE_INCLUDED
#define SPROUT_HARBOR_TERRAIN_RELIEF_VIBE_INCLUDED

// Reconstruct the sampled height field's world-space tangent gradient from
// screen derivatives. The host supplies one shared, mip-filtered height sample.
float3 HarborGroundNormalVibe(float3 normalWS, float3 positionWS, float heightMetres)
{
    float3 n = normalize(normalWS);
    float3 px = ddx(positionWS);
    float3 py = ddy(positionWS);
    float hx = ddx(heightMetres);
    float hy = ddy(heightMetres);

    // Least-squares solve for the tangent-plane gradient under an oblique view.
    float xx = dot(px, px);
    float xy = dot(px, py);
    float yy = dot(py, py);
    float determinant = xx * yy - xy * xy;
    if (determinant <= 1e-10)
        return n;

    float3 gradient = (px * (hx * yy - hy * xy)
                     + py * (hy * xx - hx * xy)) / determinant;
    gradient -= n * dot(gradient, n);

    // Bound sharp sampled transitions to keep the small-scale relief comfortable.
    float slope = length(gradient);
    gradient *= min(1.0, 0.58 / max(slope, 1e-5));
    return normalize(n - gradient);
}

#endif
