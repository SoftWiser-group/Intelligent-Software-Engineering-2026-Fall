Shader "SproutHarbor/River"
{
    Properties
    {
        [HideInInspector][NoScaleOffset] _HarborBankDepth("Riverbed depth", 2D) = "white" {}
        [HideInInspector] _HarborBankWorld("Riverbed world bounds", Vector) = (0,0,0,0)
        [HideInInspector] _HarborBankDepthMeters("Riverbed maximum depth", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" }
        Pass
        {
            HLSLPROGRAM
            #pragma vertex WaterVertex
            #pragma fragment WaterFragment
            #pragma multi_compile_local_fragment _ HARBOR_DIALOGUE
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
            #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
            #include "HarborSceneLook.hlsl"
            #include "Water/RainRipples.hlsl"
            #include "Water/HarborShoreReflection.hlsl"
            #if defined(HARBOR_DIALOGUE)
                #include "Water/Dialogue.hlsl"
            #else
                #include "Water/Spec.hlsl"
            #endif

            float _HarborStudyClock, _HarborRainRipple;
            half _HarborHideGlints, _HarborShoreWaterProbe;
            TEXTURE2D(_HarborBankDepth);
            SAMPLER(sampler_HarborBankDepth);
            CBUFFER_START(UnityPerMaterial)
                float4 _HarborBankWorld;
                float _HarborBankDepthMeters;
            CBUFFER_END

            struct WaterVaryings
            {
                float4 clipPosition : SV_POSITION;
                float2 worldXZ : TEXCOORD0;
                float viewDepth : TEXCOORD1;
            };

            WaterVaryings WaterVertex(float4 positionOS : POSITION)
            {
                WaterVaryings output;
                float3 world = TransformObjectToWorld(positionOS.xyz);
                output.clipPosition = TransformWorldToHClip(world);
                output.worldXZ = world.xz;
                output.viewDepth = -TransformWorldToView(world).z;
                return output;
            }

            half4 WaterFragment(WaterVaryings input) : SV_Target
            {
                UNITY_BRANCH if (_HarborShoreWaterProbe > .5h && _HarborShoreWaterProbe < 1.5h)
                    return half4(1, 0, 1, 1);
                float seconds = _HarborStudyClock > 0.0 ? _HarborStudyClock : _Time.y;
                bool ready = _HarborLookBand.w > .5;
                float2 strokePosition = input.worldXZ * (ready ? _HarborLookWaterShape.xy : float2(1,1));
                half glint = HarborWaterGlint(strokePosition, seconds, fwidth(strokePosition));
                half shore = saturate((12.0 - input.worldXZ.x) * 0.18);
                half3 deep = ready ? _HarborLookWaterDeep : half3(.21,.54,.57);
                half3 shallow = ready ? _HarborLookWaterShore : half3(.42,.72,.68);
                half3 highlights = ready ? _HarborLookWaterGlint : half3(.22,.21,.16);
                float depth = 0.0;
                UNITY_BRANCH if (_HarborBankDepthMeters > 0.0)
                {
                    float2 bedUV = (input.worldXZ - _HarborBankWorld.xy) * _HarborBankWorld.zw;
                    depth = SAMPLE_TEXTURE2D(_HarborBankDepth, sampler_HarborBankDepth, bedUV).r * _HarborBankDepthMeters;
                    UNITY_BRANCH if (_HarborShoreWaterProbe > 1.5h)
                        return half4((depth / _HarborBankDepthMeters).xxx, 1);
                    shore = 1.0h - smoothstep(.025h, .91h, depth);
                }
                half3 color = lerp(deep, shallow, shore);
                UNITY_BRANCH if (_HarborBankDepthMeters > 0.0)
                {
                    half sand = (1.0h - smoothstep(.02h, .28h, depth)) * .51h;
                    color = lerp(color, shallow * half3(1.15h, 1.01h, .77h), sand);

                    // Broken, faint strokes where a ripple meets the submerged shelf.
                    float phase = dot(input.worldXZ, float2(1.21, .83));
                    float lip = .042 + .014 * sin(phase + seconds * 1.14);
                    float fade = max(fwidth(depth), .007);
                    half trace = 1.0h - smoothstep(.004, .026 + fade, abs(depth - lip));
                    half gaps = smoothstep(.25h, .77h, .5h + .5h * sin(phase * 2.3 + sin(phase)));
                    color += highlights * (trace * gaps * .28h);
                }
                UNITY_BRANCH if (_HarborLookWaterShape.z > 0)
                {
                    // Long swells modulate the water body; narrow crests collect in shallow water.
                    float swell = sin(dot(input.worldXZ, float2(.92,1.47)) + seconds * .38
                                + .52 * sin(input.worldXZ.x * 1.24 - seconds * .22));
                    color += swell * _HarborLookWaterShape.z * lerp(deep, shallow, .5h);
                    glint += smoothstep(.90h, .98h, swell) * shore * _HarborLookWaterShape.w;
                }
                color += saturate(glint) * (1.0h - saturate(_HarborHideGlints)) * highlights;
                UNITY_BRANCH if (_HarborRainRipple > 0)
                {
                    half ripple = HarborRiverRain(input.worldXZ, seconds, fwidth(input.worldXZ));
                    half3 skyEdge = lerp(half3(.22h,.25h,.25h), highlights, .25h);
                    color += ripple * skyEdge * saturate(_HarborRainRipple);
                }
                #ifndef UNITY_COLORSPACE_GAMMA
                    color = SRGBToLinear(color);
                #endif
                UNITY_BRANCH if (max(_HarborLookSurfaceLight.z, _HarborShoreReady) > .001h)
                {
                    // The same waves perturb sky light, sun glints and the projected shore.
                    float2 p = input.worldXZ;
                    float a = cos(dot(p, float2(1.10, 1.67)) + seconds * .72);
                    float b = cos(dot(p, float2(-1.85, .78)) - seconds * .94);
                    half3 normalWS = normalize(half3(.15h*a - .12h*b, 1, .22h*a + .065h*b));
                    half3 view = -GetViewForwardDir();
                    half nv = saturate(dot(normalWS, view));
                    half3 reflected = reflect(-view, normalWS);
                    UNITY_BRANCH if (_HarborLookSurfaceLight.z > .001h)
                    {
                        half F = .0204h + .9796h * Pow4(1-nv) * (1-nv);
                        half sky = smoothstep(-.06h, .82h, reflected.y);
                        half3 reflection = _HarborLookHorizon * lerp(.45h, 1.0h, sky);
                        color = lerp(color, reflection, F * _HarborLookSurfaceLight.z);
                        // A swell selects the portion of water reflecting the sun. Only
                        // short, filtered capillary crests inside that portion actually glint.
                        half sunLobe = pow(saturate(dot(reflected, _HarborLookSunDirection)), 86.0h);
                        float phase = dot(p,float2(5.7,19.8)) + .88*sin(dot(p,float2(3.9,.91)) - seconds*.58) + seconds*1.36;
                        half crest = smoothstep(.73h,.94h,sin(phase)) * saturate(1.0h - .26h*fwidth(phase));
                        half sparkle = max(.55h*saturate(glint), crest*saturate(.42h + .55h*a - .20h*b));
                        half transmission = HarborCloudTransmission(float3(p.x, 0, p.y), seconds);
                        color *= lerp(half3(.74h,.83h,.90h), 1.0h.xxx, transmission);
                        color += _HarborLookDaylight * (.085h * sunLobe * sparkle * transmission * _HarborLookSurfaceLight.z
                                 * (1.0h - saturate(_HarborHideGlints)));
                    }
                    UNITY_BRANCH if (_HarborShoreReady > .5h)
                    {
                        half4 shoreImage = HarborShoreOverlay(p, view, reflected, 1.0h - nv, saturate(_HarborRainRipple));
                        color = color * (1.0h - shoreImage.a) + shoreImage.rgb;
                    }
                }
                return half4(HarborAerialPerspective(color, input.viewDepth), 1);
            }
            ENDHLSL
        }
    }
}
