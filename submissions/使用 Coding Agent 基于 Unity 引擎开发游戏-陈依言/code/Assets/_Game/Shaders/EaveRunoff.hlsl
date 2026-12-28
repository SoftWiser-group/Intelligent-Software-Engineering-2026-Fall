#ifndef SPROUT_HARBOR_EAVE_RUNOFF_INCLUDED
#define SPROUT_HARBOR_EAVE_RUNOFF_INCLUDED

// One pair per outlet. The rain sheet draws the pendant/falling drop followed by
// a small ground-plane splash at precisely the last position of the drop.
Drop EaveVertex(Seed seed, float seconds)
{
    Drop output = (Drop)0;
    output.positionCS = float4(2, 2, 2, 1);
    float kind = -seed.motion.w;
    bool canvas = kind >= 4;
    bool impact = kind == 3 || kind == 5;
    if (_EaveRunoff < .5 || (canvas && _AwningUp < .5)) return output;

    float3 start = TransformObjectToWorld(seed.landing);
    // The meadow is at zero; the thickest lane under these outlets is 2.9 cm high.
    float3 bed = TransformObjectToWorld(float3(seed.landing.x, .036, seed.landing.z));
    bed.xz += float2(.025 + .045 * seed.motion.z, -.045 - .032 * seed.motion.z);
    float fallTime = sqrt(2.0 * max(.01, start.y - bed.y) / 9.81);
    float age = frac(seed.motion.x + seconds * seed.motion.y) / seed.motion.y;
    const float growTime = .19;
    float sinceHit = age - growTime - fallTime;
    float2 uv = float2(seed.corner.x, seed.corner.y * 2.0 - 1.0);
    float3 world;
    if (impact)
    {
        float life = sinceHit / .34;
        if (life < 0 || life >= 1) return output;
        float spread = 1.0 - (1.0 - life) * (1.0 - life);
        float radius = lerp(.035, .155 + .025 * seed.motion.z, spread);
        world = bed + float3(uv.x * radius, .003, uv.y * radius);
        output.uv = half2(uv.x, uv.y + 4.0);
        output.opacity = .91h * (1.0 - life * life) * saturate(life * 14.0);
    }
    else
    {
        if (sinceHit >= 0) return output;
        float fall = saturate((age - growTime) / fallTime);
        float swell = smoothstep(0, growTime, age);
        float width = lerp(.013, .035, swell) * (1.0 - fall * .27);
        float length = lerp(.022, .051, swell) + fall * .080;
        world = start;
        world.xz = lerp(start.xz, bed.xz, fall);
        world.y = lerp(start.y - length, bed.y, fall * fall);
        // Use a vertical plane facing the camera. Its top remains attached while swelling.
        float2 across = normalize(float2(UNITY_MATRIX_V[0][0], UNITY_MATRIX_V[0][2]));
        world.xz += across * (uv.x * width);
        world.y += uv.y * length;
        output.uv = half2(uv.x, uv.y + 8.0);
        output.opacity = .88h * saturate(swell * 3.0);
    }
    output.positionCS = TransformWorldToHClip(world);
    return output;
}

half4 EaveFragment(Drop drop)
{
    half x = drop.uv.x;
    if (drop.uv.y < 6.0h)
    {
        half2 uv = half2(x, drop.uv.y - 4.0h);
        half radius = length(uv);
        half aa = max(.018h, fwidth(radius) * .65h);
        half rim = 1.0h - smoothstep(.085h, .085h + aa, abs(radius - .77h));
        // The two short gaps break the white ellipse on grass. A little foam
        // remains inside the expanding rim immediately after contact.
        half crescent = smoothstep(.08h, .41h, abs(uv.x + .63h * uv.y));
        half foam = saturate(1.0h - radius * 2.65h);
        return half4(.65h, .85h, .91h, drop.opacity * max(rim * crescent, foam * .53h));
    }
    half y = drop.uv.y - 8.0h;
    half taper = lerp(1.06h, .47h, saturate(y));
    half radius = length(half2(x / taper, y));
    half coverage = 1.0h - smoothstep(.83h, .83h + max(.035h, fwidth(radius)), radius);
    half glint = saturate(1.0h - abs(x + .27h) * 2.2h);
    half3 water = lerp(half3(.29h,.51h,.61h), half3(.85h,.96h,1.0h), glint);
    return half4(water, drop.opacity * coverage);
}
#endif
