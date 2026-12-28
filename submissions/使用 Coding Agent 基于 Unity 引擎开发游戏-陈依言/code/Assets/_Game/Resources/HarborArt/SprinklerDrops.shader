Shader "SproutHarbor/SprinklerDrops"
{
    Properties { [HideInInspector] _Started("Dawn", Float) = 0 }
    SubShader
    {
        Tags { "RenderType"="Transparent" "Queue"="Transparent" "RenderPipeline"="UniversalPipeline" }
        Pass
        {
            Name "Water drops"
            Cull Off
            ZWrite Off
            ZTest LEqual
            Blend SrcAlpha OneMinusSrcAlpha
            HLSLPROGRAM
            #pragma vertex Vertex
            #pragma fragment Fragment
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            CBUFFER_START(UnityPerMaterial)
                float _Started;
            CBUFFER_END

            struct In {float3 base : POSITION; float2 corner : TEXCOORD0; float4 jet : TEXCOORD1;};
            struct Out {float4 clip : SV_POSITION; half2 corner : TEXCOORD0; half opacity : TEXCOORD1;};

            Out Vertex(In i)
            {
                float age=max(0,_Time.y-_Started);
                float t=frac(age*1.6+i.jet.z);
                float3 direction=float3(i.jet.x,0,i.jet.y);
                float3 pos=TransformObjectToWorld(i.base)+direction*lerp(.325,1.12,t);
                pos.y+=lerp(.535,.12,t)+2.16*t*(1-t);
                pos+=float3(-direction.z,0,direction.x)*((i.jet.w-1)*.026*t);
                float3 view=TransformWorldToView(pos);
                float pixel=unity_OrthoParams.y/_ScreenParams.y;
                view.xy+=i.corner*max(.018,pixel*.95)*float2(.81,1.16);
                Out o; o.clip=mul(UNITY_MATRIX_P,float4(view,1)); o.corner=i.corner;
                o.opacity=saturate(age*9)*saturate((2.8-age)*5)*saturate(t*18)*saturate((1-t)*14);
                return o;
            }
            half4 Fragment(Out i) : SV_Target
            {
                half d=dot(i.corner,i.corner);
                half alpha=saturate((1-d)*3)*i.opacity;
                return half4(lerp(half3(.24,.68,.82),half3(.85,.98,1),saturate(1-d*1.6)),alpha*.92);
            }
            ENDHLSL
        }
    }
}
