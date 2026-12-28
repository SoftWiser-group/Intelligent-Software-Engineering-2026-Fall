Shader "Hidden/SproutHarbor/WindowLight"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always
        Blend One One
        ColorMask RGB

        Pass
        {
            Name "Art-directed window"
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WindowVertex
            #pragma fragment WindowFragment
            #define HARBOR_WINDOW_VIBE
            #include "../../Shaders/HarborWindowLight.hlsl"
            ENDHLSL
        }

        Pass
        {
            Name "Filtered window"
            HLSLPROGRAM
            #pragma target 3.5
            #pragma vertex WindowVertex
            #pragma fragment WindowFragment
            #include "../../Shaders/HarborWindowLight.hlsl"
            ENDHLSL
        }
    }
}
