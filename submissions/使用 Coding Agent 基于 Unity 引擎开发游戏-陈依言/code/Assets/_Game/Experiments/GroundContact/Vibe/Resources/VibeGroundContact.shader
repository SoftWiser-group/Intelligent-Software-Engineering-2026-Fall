Shader "Hidden/SproutHarbor/VibeGroundContact"
{
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "Queue"="Transparent+1" "RenderType"="Transparent" }
        Pass
        {
            ZWrite Off
            ZTest LEqual
            Cull Off
            Blend DstColor Zero
            HLSLPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            struct Attributes { float4 positionOS:POSITION; float2 shape:TEXCOORD0; float4 data:TEXCOORD1; };
            struct Varyings { float4 positionCS:SV_POSITION; float2 shape:TEXCOORD0; float4 data:TEXCOORD1; };
            Varyings vert(Attributes input)
            {
                Varyings output;
                output.positionCS=TransformObjectToHClip(input.positionOS.xyz);
                output.shape=input.shape;
                output.data=input.data;
                return output;
            }
            half4 frag(Varyings input):SV_Target
            {
                float2 p=abs(input.shape);
                float2 halfSize=max(input.data.xy,0.001);
                float d;
                if(input.data.z<0)
                {
                    float2 q=p-halfSize+0.12;
                    d=length(max(q,0))+min(max(q.x,q.y),0)-0.12;
                }
                else d=length(p/halfSize)-1;
                float edge=max(abs(input.data.z),0.025);
                float alpha=(1-smoothstep(0,edge,d))*saturate(input.data.w);
                return half4(lerp(half3(1,1,1),half3(.40,.45,.52),alpha),1);
            }
            ENDHLSL
        }
    }
}
