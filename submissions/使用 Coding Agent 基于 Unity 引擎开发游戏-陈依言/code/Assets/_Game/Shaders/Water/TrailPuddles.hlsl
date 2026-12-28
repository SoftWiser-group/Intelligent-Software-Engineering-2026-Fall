#ifndef HARBOR_TRAIL_PUDDLES_INCLUDED
#define HARBOR_TRAIL_PUDDLES_INCLUDED

#include "RainRipples.hlsl"

float _HarborStudyClock, _HarborTrailWetness, _HarborTrailBasinCount;
float4 _HarborTrailCenters[6], _HarborTrailAxes[6], _HarborTrailContacts[4];

float HarborTrailStepRings(float2 worldXZ, float seconds, float pixel)
{
    float response=0;
    float filterWidth=rcp(max(.003, pixel*1.3));
    [unroll] for(int i=0;i<4;i++)
    {
        float4 impact=_HarborTrailContacts[i];
        float age=(seconds-impact.z)/.64;
        float fade=impact.w*saturate(age*12.0)*(1.0-smoothstep(.30,1.0,age));
        float2 delta=worldXZ-impact.xy;
        float radial=length(delta);
        float radius=.028+.32*saturate(age);
        float rise=HarborRainCrest(radial-radius,.012,filterWidth);
        float echo=HarborRainCrest(radial-radius+.061,.008,filterWidth);
        float facing=dot(delta,float2(-.51,.86))/max(radial,.005);
        response+=fade*(rise*(.57+.43*facing)-echo*.31);
    }
    return response;
}

half3 HarborWetTrail(half3 dryEarth, float3 worldPos, half3 view)
{
    float2 worldXZ=worldPos.xz;
    float footprint=max(fwidth(worldXZ.x),fwidth(worldXZ.y));
    half3 earth=lerp(dryEarth,dryEarth*half3(.74h,.77h,.80h),_HarborTrailWetness);
    float best=4.0;
    float4 edgeData=float4(0,0,1,0);
    [loop] for(int i=0;i<(int)_HarborTrailBasinCount;i++)
    {
        float4 basin=_HarborTrailCenters[i], axes=_HarborTrailAxes[i];
        float2 d=worldXZ-basin.xy;
        float2 q=float2(dot(d,axes.xy),dot(d,axes.zw));
        float squareDistance=dot(q,q);
        if(squareDistance<best)
        {
            best=squareDistance;
            edgeData=float4(q,basin.zw);
        }
    }
    UNITY_BRANCH if(best>1.82)return earth;

    float2 q=edgeData.xy;
    float edge=sqrt(best) + .075*sin(dot(q,float2(4.8,5.2))+edgeData.w)
        + .031*sin(dot(q,float2(8.2,-3.8))+edgeData.w);
    float soft=clamp(footprint/max(.12,edgeData.z),.028,.15);
    half water=1.0h-smoothstep(.91h-soft,.98h+soft,edge);
    half damp=(1.0h-smoothstep(.98h,1.20h,edge))*(1.0h-water);
    earth*=1.0h-.17h*damp;
    UNITY_BRANCH if(water<=.001h)return earth;

    float seconds=_HarborStudyClock>0.0 ? _HarborStudyClock : _Time.y;
    half ripples=HarborRainImpact(worldXZ*4.9,seconds,footprint*4.9,float2(-.60,.8));
    half steps=HarborTrailStepRings(worldXZ,seconds,footprint);
    // A water film retains the dark earth below and reflects the existing sky palette.
    // Give the Fresnel lobe a broad base so it reads from the overhead farm camera.
    half3 n=normalize(half3(.035h*sin(worldXZ.y*5.3+seconds*.92),1,.045h*cos(worldXZ.x*4.1-seconds*1.18)));
    half grazing=1.0h-saturate(dot(n,view));
    half fresnel=.02h+.98h*Pow4(grazing)*grazing;
    half skyBand=smoothstep(.20h,.90h,reflect(-view,n).y);
    half3 sky=lerp(_HarborLookHorizon*.61h,
                   _HarborLookHorizon*.93h+_HarborLookSkyFill*.085h,skyBand);
    // Keep the silt visible at the edge. More of the soft sky wash reads in the deeper centre.
    half depth=1.0h-smoothstep(.23h,1.00h,edge);
    half skyWash=smoothstep(-.50h,.62h,sin(dot(worldXZ,float2(2.40,-1.09))+.17*seconds));
    sky*=.79h+.35h*skyWash;
    half3 silt=earth*lerp(half3(.83h,.88h,.91h),half3(.48h,.60h,.70h),depth);
    half3 pool=lerp(silt,sky,saturate(.18h+.49h*depth+fresnel*.63h));
    half meniscus=smoothstep(.73h,.85h,edge)*(1.0h-smoothstep(.85h,.94h,edge));
    half facing=saturate(.21h+dot(q,float2(-.32,.64)));
    pool+=sky*(meniscus*facing*.16h);
    pool+=(ripples*.119h+steps*.20h)*half3(.71h,.87h,1.0h);
    return lerp(earth,max(0,pool),water*_HarborTrailWetness);
}

#endif
