Shader "SproutHarbor/AquariumGlass"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent-20" "RenderType"="Transparent" }
        Pass
        {
            Cull Back
            ZWrite Off
            Blend One OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma target 3.0
            #pragma vertex AquariumVertex
            #pragma fragment AquariumFragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            float3 _HarborLookHorizon;
            float _HarborNight;

            struct Attributes
            {
                float4 position : POSITION;
                half3 normal : NORMAL;
                float3 uv : TEXCOORD0;
            };

            struct Varyings
            {
                float4 clip : SV_POSITION;
                float3 world : TEXCOORD0;
                half3 normal : TEXCOORD1;
                float3 uv : TEXCOORD2;
            };

            Varyings AquariumVertex(Attributes input)
            {
                Varyings output;
                output.world = TransformObjectToWorld(input.position.xyz);
                output.clip = TransformWorldToHClip(output.world);
                output.normal = TransformObjectToWorldNormal(input.normal);
                output.uv = input.uv;
                return output;
            }

            half4 AquariumFragment(Varyings input) : SV_Target
            {
                float2 uv = input.uv.xy;
                half grazing = 1.0h - saturate(dot(normalize(input.normal), GetWorldSpaceNormalizeViewDir(input.world)));
                half reflected = grazing * grazing * grazing;
                half3 sky = lerp(half3(.46h,.66h,.69h), (half3)_HarborLookHorizon, .62h);
                half3 waterTint = lerp(half3(.133h,.38h,.46h), _HarborLookHorizon, .29h);
                half alpha;
                half3 color;
                if (input.uv.z > .5)
                {
                    float wave = uv.x * 13.0 + uv.y * 15.0 + _Time.y * 1.03
                        + .8 * sin(uv.y * 15.0 - _Time.y * 1.4);
                    float bands = max(0.0, sin(wave));
                    half caustic = smoothstep(.89, .99, bands);
                    half edge = 1.0h - smoothstep(.014h,.056h,min(uv.y, 1.0h-uv.y));
                    alpha = .13h + .11h * reflected + .10h * caustic + .19h * edge;
                    color = lerp(waterTint, sky, .37h + .45h * caustic);
                }
                else
                {
                    float angle = uv.x * .68 + uv.y;
                    half broad = (1.0h - smoothstep(.035h, .118h, abs(angle-.95))) * .12h;
                    half narrow = (1.0h - smoothstep(.012h, .033h, abs(angle-1.10))) * .07h;
                    half meniscus = (1.0h - smoothstep(.006h,.023h,abs(uv.y-.934h))) * .14h;
                    half below = 1.0h - smoothstep(.915h,.947h,uv.y);
                    alpha = .032h + below * (.058h + .046h*(1.0h-uv.y))
                        + .24h * reflected + broad + narrow + meniscus;
                    color = lerp(waterTint, sky, saturate(reflected + 3.0h*(broad + narrow + meniscus)));
                }
                color *= lerp(1.0h,.42h,saturate(_HarborNight));
                return half4(color * alpha, alpha);
            }
            ENDHLSL
        }
    }
}
