Shader "SproutHarbor/Contact"
{
 SubShader { Tags {"RenderPipeline"="UniversalPipeline" "Queue"="Transparent" "RenderType"="Transparent"}
 Pass { ZWrite Off Cull Off Blend DstColor Zero
 HLSLPROGRAM
 #pragma vertex vert
 #pragma fragment frag
 #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
 struct V{float4 pos:SV_POSITION;half2 uv:TEXCOORD0;};
 V vert(float4 v:POSITION,float2 uv:TEXCOORD0){V o;o.pos=TransformObjectToHClip(v.xyz);o.uv=uv*2-1;return o;}
 half4 frag(V i):SV_Target{half d=dot(i.uv,i.uv);half a=1-smoothstep(.03h,1.h,d);return half4(lerp(half3(1,1,1),half3(.46h,.52h,.61h),a),1);}
 ENDHLSL }
 }
}