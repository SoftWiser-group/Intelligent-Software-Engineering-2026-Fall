Shader "Hidden/SproutHarbor/RiverMist"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always

        Pass
        {
            Name "Vibe Full Resolution"
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma vertex HarborMistVertex
            #pragma fragment HarborMistFull
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #define HARBOR_MIST_USE_VIBE
            #include "../../Shaders/Fog/HarborRiverMist.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "Spec Full Resolution Reference"
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma vertex HarborMistVertex
            #pragma fragment HarborMistFull
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "../../Shaders/Fog/HarborRiverMist.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "Spec Integration"
            HLSLPROGRAM
            #pragma vertex HarborMistVertex
            #pragma fragment HarborMistQuarter
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "../../Shaders/Fog/HarborRiverMist.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "Spec Resolve"
            Blend One OneMinusSrcAlpha
            ColorMask RGB
            HLSLPROGRAM
            #pragma vertex HarborMistVertex
            #pragma fragment HarborMistResolve
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE
            #include "../../Shaders/Fog/HarborRiverMist.hlsl"
            ENDHLSL
        }
    }
}
