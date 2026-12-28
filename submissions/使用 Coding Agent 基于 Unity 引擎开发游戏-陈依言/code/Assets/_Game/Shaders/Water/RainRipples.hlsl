#ifndef HARBOR_RAIN_RIPPLES_INCLUDED
#define HARBOR_RAIN_RIPPLES_INCLUDED

// Integrate the narrow crest across a pixel. A subpixel ring loses energy
// smoothly as the river recedes into the wide farm view.
float HarborRainCrest(float radialOffset, float halfWidth, float inverseFootprint)
{
    return saturate(.5 + (radialOffset + halfWidth) * inverseFootprint)
         - saturate(.5 + (radialOffset - halfWidth) * inverseFootprint);
}

float HarborRainImpact(float2 grid, float seconds, float footprint, float2 lightAxis)
{
    float2 cell = floor(grid);
    float3 hash = frac(cell.xyx * float3(.1031, .11369, .13787));
    hash += dot(hash, hash.yzx + 19.19);
    float3 seed = frac((hash.xxy + hash.yzz) * hash.zyx);

    float timer = seconds * (.64 + .34 * seed.y) + seed.z;
    float age = frac(timer);
    // Move the next drop only after the previous crest has disappeared.
    float2 site = .5 + .37 * (frac(seed.xy + floor(timer) * float2(.382, .618)) - .5);
    float2 delta = frac(grid) - site;
    float d2 = dot(delta, delta);
    float invDist = rsqrt(max(d2, .000001));
    float radius = .018 + .28 * age;
    float offset = d2 * invDist - radius;
    float facing = dot(delta, lightAxis) * invDist;

    float invPixel = rcp(max(.006, footprint));
    float leading = HarborRainCrest(offset, .016, invPixel);
    float echo = HarborRainCrest(offset + .068, .012, invPixel) * smoothstep(.18, .44, age);
    float envelope = smoothstep(.015, .10, age) * (1.0 - smoothstep(.36, .88, age));
    // Light and dark arcs on opposing slopes read as displaced water in both paint styles.
    return envelope * (leading * (.36 + .64 * facing) + echo * (.12 - .27 * facing));
}

half HarborRiverRain(float2 worldXZ, float seconds, float2 footprint)
{
    float pixel = max(footprint.x, footprint.y);
    float first = HarborRainImpact(worldXZ * 1.06, seconds, pixel * 1.06, float2(-.6, .8));
    // The second lattice is coarser and rotated, with the same lighting axis in world space.
    float2 rotated = float2(dot(worldXZ,float2(.8,.6)), dot(worldXZ,float2(-.6,.8)));
    float second = HarborRainImpact(rotated * .84 + float2(8.37,5.91), seconds,
                                    pixel * .84, float2(0,1));
    return (half)clamp(first + .83 * second, -.50, 1.20);
}

#endif
