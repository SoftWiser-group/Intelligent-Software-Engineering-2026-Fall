#ifndef HARBOR_CROWN_MOTION
#define HARBOR_CROWN_MOTION
float _HarborCrownClock;
float HarborCrownSeconds() { return _HarborCrownClock>0.0 ? _HarborCrownClock : _Time.y; }
half HarborLeafWeight(half3 paint)
{
    return smoothstep(.015h,.060h,paint.g-paint.r)*smoothstep(.045h,.13h,paint.g-paint.b);
}
// FBX mesh units can vary. Compute a metre-space, root-relative basis before bending.
float3 HarborCrownRight()
{
    return normalize(float3(unity_ObjectToWorld._m00,0,unity_ObjectToWorld._m20)+float3(.00001,0,0));
}
float3 HarborWorldToCrown(float3 ws,bool unit=false)
{
    float3 right=HarborCrownRight();
    float3 v=float3(dot(ws,right),ws.y,dot(ws,cross(right,float3(0,1,0))));
    return unit?normalize(v):v;
}
float3 HarborCrownToWorld(float3 os,bool unit=false)
{
    float3 right=HarborCrownRight();
    float3 v=os.x*right+float3(0,os.y,0)+os.z*cross(right,float3(0,1,0));
    return unit?normalize(v):v;
}
float3 HarborRestCoordinates(float3 positionWS)
{
    return HarborWorldToCrown(positionWS-TransformObjectToWorld(float3(0,0,0)));
}
float3 HarborBentPosition(float3 positionOS,half3 pigment,float4 attachment)
{
    // Each fruit, calyx and pedicel samples one branch tip. Leaves retain their per-vertex bend.
    float3 sampleWS=TransformObjectToWorld(lerp(positionOS,attachment.xyz,attachment.w));
    float height=sampleWS.y-TransformObjectToWorld(float3(0,0,0)).y;
    float weight=lerp(HarborLeafWeight(pigment),1.0,attachment.w)*smoothstep(.9,2.75,height);
    float t=HarborCrownSeconds();
    float gust=sin(t*1.28+dot(sampleWS.xz,float2(.39,.21)))+.28*sin(t*2.43+height*1.23+sampleWS.z*.59);
    float flex=weight*gust*.066;
    float3 offsetWS=float3(flex,-.10*abs(flex),flex*.47);
    return positionOS+mul((float3x3)GetWorldToObjectMatrix(),offsetWS);
}
#endif
