Shader "SproutHarbor/KitchenSteam"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent" }
        Pass
        {
            Cull Off ZWrite Off Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex SteamVertex
            #pragma fragment SteamFragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct SteamVaryings { float4 clip : SV_POSITION; float2 uv : TEXCOORD0; };
            SteamVaryings SteamVertex(float4 position : POSITION,float2 uv : TEXCOORD0)
            {
                SteamVaryings output;
                output.clip=TransformObjectToHClip(position.xyz);
                output.uv=uv;
                return output;
            }
            half Wisp(float2 uv,float center,float phase)
            {
                float progress=frac(_Time.y*.52+phase);
                float height=uv.y-progress;
                float bend=sin(uv.y*6.8-_Time.y*1.9+phase*5)*(.027+.077*uv.y);
                float offset=abs(uv.x-center-bend);
                float width=.042+.020*uv.y;
                float aa=max(.006,fwidth(offset));
                float stroke=1-smoothstep(width-aa,width+aa,offset);
                float life=smoothstep(.02,.19,progress)*(1-smoothstep(.64,1,progress));
                return stroke*(1-smoothstep(.025,.24,abs(height)))*life;
            }
            half4 SteamFragment(SteamVaryings input) : SV_Target
            {
                float2 uv=input.uv;
                half alpha=max(Wisp(uv,.36,0),Wisp(uv,.64,.5))*.58h;
                return half4(.98h,.93h,.81h,alpha);
            }
            ENDHLSL
        }
    }
}
