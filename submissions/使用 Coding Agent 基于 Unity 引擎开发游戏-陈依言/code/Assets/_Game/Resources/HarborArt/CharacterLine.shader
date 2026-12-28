Shader "Hidden/SproutHarbor/CharacterLine"
{
    Properties
    {
        _HarborInk("Ink", Color) = (.18,.122,.13,1)
        _HarborInkShape("Width, opacity, pigment mix, light attenuation", Vector) = (1.38,.78,.46,.26)
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "CharacterLine"
            Cull Front
            ZTest LEqual
            ZWrite Off
            Blend SrcAlpha OneMinusSrcAlpha

            HLSLPROGRAM
            #pragma vertex Vert
            #pragma fragment Frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

            CBUFFER_START(UnityPerMaterial)
                half4 _HarborInk;
                half4 _HarborInkShape;
            CBUFFER_END
            float4 _HarborLookSunDirection;

            struct Attributes
            {
                float3 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 color : COLOR;
            };

            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                half4 ink : TEXCOORD0;
            };

            Varyings Vert(Attributes input)
            {
                Varyings output;
                VertexPositionInputs p = GetVertexPositionInputs(input.positionOS);
                float3 n = TransformObjectToWorldNormal(input.normalOS);
                float4 clip = p.positionCS;
                float4 derivative = mul(UNITY_MATRIX_P, float4(TransformWorldToViewDir(n), 0));
                float2 raster = GetScaledScreenParams().xy;
                // Measure the derivative of clip.xy / clip.w in pixels before normalizing.
                float2 projected = (derivative.xy * clip.w - clip.xy * derivative.w) * raster;
                float2 direction = projected * rsqrt(max(dot(projected, projected), 1e-8));
                half lit = smoothstep(-.22h, .62h, dot(n, _HarborLookSunDirection.xyz));
                float attenuation = 1 - lit * _HarborInkShape.w;
                float width = _HarborInkShape.x * (raster.y / 900.0) * lerp(.85, 1.0, attenuation);
                clip.xy += direction * (2.0 * width / raster) * clip.w;
                // Give opaque paint and foreground objects priority at near-coincident depths.
                float4 behind = mul(UNITY_MATRIX_P, float4(p.positionVS - float3(0, 0, .0025), 1));
                clip.z = behind.z * (clip.w / max(behind.w, 1e-6));
                output.positionCS = clip;
                half3 ink = lerp(_HarborInk.rgb, input.color.rgb * .56h, _HarborInkShape.z);
                output.ink = half4(ink, _HarborInkShape.y * attenuation);
                return output;
            }

            half4 Frag(Varyings input) : SV_Target
            {
                return input.ink;
            }
            ENDHLSL
        }
    }
}
