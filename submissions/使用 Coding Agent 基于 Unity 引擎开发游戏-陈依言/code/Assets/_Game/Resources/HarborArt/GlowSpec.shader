Shader "Hidden/SproutHarbor/GlowSpec"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" }
        Cull Off ZWrite Off ZTest Always

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"

        TEXTURE2D(_HarborGlowInput);
        TEXTURE2D(_HarborGlowDetail);
        float2 _HarborGlowStep;
        float3 _HarborGlowParameters;

        struct Varyings
        {
            float4 positionCS : SV_POSITION;
            float2 uv : TEXCOORD0;
        };

        Varyings GlowVertex(uint vertexID : SV_VertexID)
        {
            Varyings output;
            output.positionCS = GetFullScreenTriangleVertexPosition(vertexID);
            output.uv = GetFullScreenTriangleTexCoord(vertexID);
            return output;
        }

        // Full-screen UVs follow the destination. Flip each input only when its graph origin differs.
        float2 SourceUV(float2 uv, float flip)
        {
            uv.y = lerp(uv.y, 1.0 - uv.y, flip);
            return uv;
        }

        float3 GlowSample(float2 uv)
        {
            return SAMPLE_TEXTURE2D(_HarborGlowInput, sampler_LinearClamp, uv).rgb;
        }

        float4 Downsample(Varyings input) : SV_Target
        {
            float2 uv = SourceUV(input.uv, _HarborGlowParameters.x);
            float2 step = _HarborGlowStep;
            // Four bilinear samples average a 4x4 footprint at an exact quarter scale.
            float3 energy = GlowSample(uv + step) + GlowSample(uv - step)
                + GlowSample(uv + float2(step.x, -step.y))
                + GlowSample(uv + float2(-step.x, step.y));
            return float4(energy * 0.25, 0.0);
        }

        float4 Blur(Varyings input) : SV_Target
        {
            float2 uv = SourceUV(input.uv, _HarborGlowParameters.x);
            // Adjacent Gaussian weights are paired by bilinear sampling.
            float2 nearOffset = _HarborGlowStep * 1.3846154;
            float2 farOffset = _HarborGlowStep * 3.2307692;
            float3 energy = GlowSample(uv) * 0.2270270
                + (GlowSample(uv + nearOffset) + GlowSample(uv - nearOffset)) * 0.3162162
                + (GlowSample(uv + farOffset) + GlowSample(uv - farOffset)) * 0.0702703;
            return float4(energy, 0.0);
        }

        float4 Composite(Varyings input) : SV_Target
        {
            float3 wideGlow = GlowSample(SourceUV(input.uv, _HarborGlowParameters.x));
            float3 narrowGlow = SAMPLE_TEXTURE2D(_HarborGlowDetail, sampler_LinearClamp,
                SourceUV(input.uv, _HarborGlowParameters.y)).rgb;
            return float4(lerp(wideGlow, narrowGlow, 0.25) * saturate(_HarborGlowParameters.z), 0.0);
        }
        ENDHLSL

        Pass
        {
            Name "Downsample"
            HLSLPROGRAM
            #pragma vertex GlowVertex
            #pragma fragment Downsample
            ENDHLSL
        }

        Pass
        {
            Name "Blur"
            HLSLPROGRAM
            #pragma vertex GlowVertex
            #pragma fragment Blur
            ENDHLSL
        }

        Pass
        {
            Name "Composite"
            Blend One One
            ColorMask RGB
            HLSLPROGRAM
            #pragma vertex GlowVertex
            #pragma fragment Composite
            ENDHLSL
        }
    }
}
