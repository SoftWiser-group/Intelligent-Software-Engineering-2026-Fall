Shader "Hidden/SproutHarbor/GlowSource"
{
    Properties
    {
        [HideInInspector] _Cull("Cull", Float) = 2
        [HideInInspector] _HarborWindowGlow("Window emission", Float) = 0
        [HideInInspector] _HarborLampGlow("Lantern emission", Float) = 0
    }

    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Cull [_Cull]
        ZTest Equal
        ZWrite Off

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
        #include "../../Shaders/HarborSceneLook.hlsl"

        CBUFFER_START(UnityPerMaterial)
            float _Cull, _HarborWindowGlow, _HarborLampGlow;
            float4 _HarborFinishPalette[12];
        CBUFFER_END

        float _HarborNight, _HarborPracticalMode;

        struct Attributes
        {
            float3 positionOS : POSITION;
            half4 pigment : COLOR;
        };

        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            half glass : TEXCOORD0;
            float viewDepth : TEXCOORD1;
            half fog : TEXCOORD2;
        };

        Varyings GlowSourceVertex(Attributes input)
        {
            Varyings o;
            float3 positionWS = TransformObjectToWorld(input.positionOS);
            o.positionCS = TransformWorldToHClip(positionWS);
            o.viewDepth = -TransformWorldToView(positionWS).z;
            o.fog = ComputeFogFactor(o.positionCS.z);
            o.glass = 0;
            [unroll] for (int i = 0; i < 12; i++)
            {
                float4 swatch = _HarborFinishPalette[i];
                float3 delta = abs(input.pigment.rgb - swatch.rgb);
                half match = step(max(delta.x, max(delta.y, delta.z)), .006);
                o.glass = max(o.glass, match * saturate(-swatch.w));
            }
            return o;
        }

        half2 GlassWeights(half glass)
        {
            half window = saturate(_HarborNight * _HarborWindowGlow * glass);
            half lantern = step(.5h, _HarborPracticalMode) * saturate(_HarborNight * _HarborLampGlow * glass);
            clip(max(window, lantern) - .001h);
            return half2(window * (1.0h-lantern), lantern);
        }

        half3 AirTransmission(half3 radiance, Varyings i)
        {
            half3 visible = HarborAerialPerspective(radiance, i.viewDepth) - HarborAerialPerspective(0, i.viewDepth);
            return MixFogColor(visible, half3(0,0,0), i.fog);
        }

        half4 MaskFragment(Varyings i) : SV_Target
        {
            half2 weights = GlassWeights(i.glass);
            half3 energy = half3(2.52h, .55h, .21h) * weights.x + half3(2.72h, .70h, .34h) * weights.y;
            return half4(AirTransmission(energy, i), 0);
        }

        half4 RadianceFragment(Varyings i) : SV_Target
        {
            half2 weights = GlassWeights(i.glass);
            // Raise the red channel of the warm glass into HDR without whitening the pane.
            half3 boost = half3(1.60h, .01h, 0) * weights.x + half3(1.60h, .01h, .01h) * weights.y;
            return half4(AirTransmission(boost, i), 0);
        }
        ENDHLSL

        Pass
        {
            Name "Mask"
            HLSLPROGRAM
            #pragma vertex GlowSourceVertex
            #pragma fragment MaskFragment
            #pragma multi_compile_fog
            ENDHLSL
        }

        Pass
        {
            Name "HDR Radiance"
            Blend One One
            ColorMask RGB
            HLSLPROGRAM
            #pragma vertex GlowSourceVertex
            #pragma fragment RadianceFragment
            #pragma multi_compile_fog
            ENDHLSL
        }
    }
}
