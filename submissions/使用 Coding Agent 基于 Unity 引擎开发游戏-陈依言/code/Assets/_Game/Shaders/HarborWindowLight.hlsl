#ifndef SPROUT_HARBOR_WINDOW_LIGHT_INCLUDED
#define SPROUT_HARBOR_WINDOW_LIGHT_INCLUDED

#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
#include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/DeclareDepthTexture.hlsl"

#if defined(HARBOR_WINDOW_VIBE)
    #include "../Experiments/WindowLight/Vibe.hlsl"
    #define WindowPane WindowPaneVibe
#else
    #include "../Experiments/WindowLight/Spec.hlsl"
    #define WindowPane WindowPaneSpec
#endif

float4x4 _WindowViewportToWorld;
float4 _WindowDepthSize, _WindowOrigins, _WindowScreen;
float3 _WindowRoomOrigin, _WindowRoomMin, _WindowRoomMax;
float4 _WindowAperture, _WindowOpening, _WindowLean, _WindowColor, _WindowPower;
float4 _WindowBlockerMin[24], _WindowBlockerMax[24];

struct WindowVaryings
{
    float4 positionCS : SV_POSITION;
    float2 viewportUV : TEXCOORD0;
    float3 origin : TEXCOORD1;
    float3 ray : TEXCOORD2;
};

float2 WindowTextureUV(float2 viewport, float topLeft)
{
    return float2(viewport.x, lerp(viewport.y, 1.0 - viewport.y, topLeft));
}

WindowVaryings WindowVertex(uint id : SV_VertexID)
{
    static const float2 corners[6] = {
        float2(0, 0), float2(1, 0), float2(1, 1),
        float2(0, 0), float2(1, 1), float2(0, 1)
    };

    WindowVaryings o;
    o.viewportUV = lerp(_WindowScreen.xy, _WindowScreen.zw, corners[id]);
    float2 nativeUV = WindowTextureUV(o.viewportUV, _WindowOrigins.x);
    #if UNITY_UV_STARTS_AT_TOP
        nativeUV.y = 1.0 - nativeUV.y;
    #endif
    o.positionCS = float4(nativeUV * 2.0 - 1.0, UNITY_NEAR_CLIP_VALUE, 1);

    float4 p = mul(_WindowViewportToWorld, float4(o.viewportUV * 2.0 - 1.0, 0, 1));
    float3 worldPosition = p.xyz / p.w;
    float3 eye = GetCameraPositionWS();
    float3 forward = -UNITY_MATRIX_V[2].xyz;
    float forwardDepth = dot(worldPosition - eye, forward);
    o.origin = lerp(eye, worldPosition - forward * forwardDepth, unity_OrthoParams.w) - _WindowRoomOrigin;
    o.ray = lerp((worldPosition - eye) / max(forwardDepth, 1e-5), forward, unity_OrthoParams.w);
    return o;
}

float2 WindowSlab(float3 origin, float3 invDir, float3 low, float3 high)
{
    float3 a = (low - origin) * invDir;
    float3 b = (high - origin) * invDir;
    float3 entering = min(a, b);
    float3 leaving = max(a, b);
    return float2(max(entering.x, max(entering.y, entering.z)), min(leaving.x, min(leaving.y, leaving.z)));
}

float3 WindowInverse(float3 direction)
{
    return (2.0 * step(0, direction) - 1.0) / max(abs(direction), 1e-5);
}

// Shear the room into the coordinates of parallel rays entering the back window.
float3 WindowProject(float3 worldPosition)
{
    float inward = _WindowAperture.z - worldPosition.z;
    return float3(worldPosition.xy - _WindowAperture.xy - inward * _WindowLean.xy, inward);
}

float WindowTransmission(float3 projected, float extraSoftness)
{
    float edge = .013 + projected.z * .018 + _WindowLean.z + extraSoftness;
    float2 softness = edge / _WindowOpening.xy;
    float2 pane = projected.xy / _WindowOpening.xy;
    float decay = 1.0 - smoothstep(2.8, _WindowAperture.w, projected.z);
    return WindowPane(pane, _WindowOpening.zw, softness) * decay;
}

float WindowSurfaceVisibility(float3 receiver, float inward)
{
    float3 direction = float3(-_WindowLean.xy, 1);
    float3 origin = receiver + .022 * direction;
    float3 inverse = WindowInverse(direction);
    [loop] for (int i = 0; i < (int)_WindowLean.w; i++)
    {
        float3 low = _WindowBlockerMin[i].xyz;
        float3 high = _WindowBlockerMax[i].xyz;
        // A proxy may enclose its own visible polygons, so test the other objects.
        if (all(receiver >= low - .035) && all(receiver <= high + .035)) continue;
        float2 range = WindowSlab(origin, inverse, low, high);
        if (range.y > max(range.x, 0) && range.x < inward - .022)
            return .07;
    }
    return 1.0;
}

float WindowAir(float3 origin, float3 dir, float depth)
{
    float2 interval = WindowSlab(origin, WindowInverse(dir), _WindowRoomMin, _WindowRoomMax);
    float3 projectedOrigin = WindowProject(origin);
    float3 projectedDir = float3(dir.xy + dir.z * _WindowLean.xy, -dir.z);
    float2 paddedOpening = _WindowOpening.xy + .19;
    float2 beam = WindowSlab(projectedOrigin, WindowInverse(projectedDir),
        float3(-paddedOpening, 0), float3(paddedOpening, _WindowAperture.w));
    float begin = max(0, max(interval.x, beam.x));
    float end = min(depth, min(interval.y, beam.y));
    if (end <= begin) return 0;

    int taps = (int)_WindowPower.z;
    float stepLength = (end - begin) / taps;
    float integral = 0;
    [loop] for (int i = 0; i < taps; i++)
    {
        float3 p = projectedOrigin + projectedDir * (begin + (i + .5) * stepLength);
        integral += WindowTransmission(p, .032);
    }

    // Bounded single scattering keeps the beam legible without flattening the room.
    return 1.0 - exp(-.68 * integral * stepLength);
}

half4 WindowFragment(WindowVaryings input) : SV_Target
{
    float2 depthUV = WindowTextureUV(input.viewportUV, _WindowOrigins.y);
    uint2 pixel = (uint2)min(saturate(depthUV) * _WindowDepthSize.xy, _WindowDepthSize.xy - 1);
    float raw = LoadSceneDepth(pixel);
    float eyeDepth = unity_OrthoParams.w > .5 ? LinearDepthToEyeDepth(raw) : LinearEyeDepth(raw, _ZBufferParams);
    float rayLength = max(length(input.ray), .00001);
    float3 dir = input.ray / rayLength;
    float3 receiver = input.origin + eyeDepth * input.ray;

    // Derive a facing term from depth without a second normal buffer.
    float3 dx = ddx(receiver);
    float3 dy = ddy(receiver);
    float3 normal = SafeNormalize(cross(dx, dy));
    normal *= dot(normal, dir) > 0 ? -1 : 1;
    float facing = saturate(dot(normal, normalize(float3(-_WindowLean.xy, 1))));
    float shape = max(dot(dx, dx), dot(dy, dy)) < .10 ? lerp(.30, 1.0, facing) : .55;

    float surface = 0;
    if (all(receiver >= _WindowRoomMin - .025) && all(receiver <= _WindowRoomMax))
    {
        float3 pane = WindowProject(receiver);
        if (pane.z > .018 && pane.z < _WindowAperture.w)
        {
            float transmission = WindowTransmission(pane, 0);
            if (transmission > .001)
                surface = transmission * shape * WindowSurfaceVisibility(receiver, pane.z);
        }
    }

    float air = WindowAir(input.origin, dir, eyeDepth * rayLength);
    return half4(_WindowColor.rgb * (surface * _WindowPower.x + air * _WindowPower.y), 0);
}

#endif
