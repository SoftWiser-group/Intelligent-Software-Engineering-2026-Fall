Shader "SproutHarbor/Spring rain"
{
    Properties
    {
        [HideInInspector] _AwningUp("Awning raised", Float) = 0
        [HideInInspector] _EaveRunoff("Eave runoff", Float) = 1
    }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Rain"
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex RainVertex
            #pragma fragment RainFragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                float _AwningUp, _EaveRunoff;
            CBUFFER_END
            float _HarborStudyClock, _HarborNight;

            struct Seed
            {
                float3 landing : POSITION;
                float2 corner : TEXCOORD0;
                float4 motion : TEXCOORD1;
            };
            struct Drop
            {
                float4 positionCS : SV_POSITION;
                half2 uv : TEXCOORD0;
                half opacity : TEXCOORD1;
            };

            #include "../../Shaders/EaveRunoff.hlsl"

            Drop RainVertex(Seed seed)
            {
                Drop output;
                float seconds = _HarborStudyClock > 0 ? _HarborStudyClock : _Time.y;
                if (seed.motion.w < -1.0) return EaveVertex(seed, seconds);
                float phase = 1.0 - frac(seed.motion.x + seconds * seed.motion.y);
                float bottom = lerp(seed.landing.y, seed.motion.w, _AwningUp);
                float height = lerp(bottom, 8.2, phase);
                float3 up = float3(-.16 - seed.motion.x * .07, 1, .045);
                float3 world = TransformObjectToWorld(float3(seed.landing.x, 0, seed.landing.z));
                world += up * (height + seed.corner.y * seed.motion.z);
                float3 across = normalize(cross(GetWorldSpaceNormalizeViewDir(world), up));
                // Keep subpixel drops readable when the window or farm view is small.
                float pixel = unity_OrthoParams.y / _ScreenParams.y;
                float halfWidth = max(.012, pixel * .72);
                world += across * (seed.corner.x * halfWidth);
                output.positionCS = TransformWorldToHClip(world);
                output.uv = seed.corner;
                output.opacity = (.37h + .20h * seed.motion.x) * saturate(.014 / halfWidth)
                               * saturate(phase * 20.0) * saturate((1.0 - phase) * 12.0);
                return output;
            }

            half4 RainFragment(Drop drop) : SV_Target
            {
                half4 color;
                if (drop.uv.y > 1.5h)
                    color = EaveFragment(drop);
                else
                {
                    half edges = saturate((1.0h - abs(drop.uv.x)) * 1.75h);
                    half tail = (1.0h - drop.uv.y * .78h) * saturate(drop.uv.y * 10.0h);
                    color = half4(.66h, .82h, .89h, drop.opacity * edges * tail);
                }
                color.rgb *= lerp(1.0h.xxx, half3(.64h, .73h, .83h), _HarborNight);
                return color;
            }
            ENDHLSL
        }
    }
}
