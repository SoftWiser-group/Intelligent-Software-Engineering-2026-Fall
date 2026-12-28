Shader "SproutHarbor/Painted"
{
    Properties
    {
        _BaseColor("Paint", Color) = (1,1,1,1)
        _Cull("Cull", Float) = 2
        [HideInInspector] _HarborCameraOccluder("Camera occluder", Float) = 0
        [HideInInspector] _HarborSeasonalLeaves("Seasonal foliage", Float) = 0
        [HideInInspector] _HarborWetFurrows("Water in furrows", Float) = 0
        [HideInInspector] _HarborSnowSurface("Snow receiver and minimum height", Vector) = (0,0,0,0)
        [HideInInspector] _HarborDirtTrail("Weather affects dirt trail", Float) = 0
        [HideInInspector][NoScaleOffset] _HarborTerrainHeight("Ground height fields", 2D) = "gray" {}
        [HideInInspector] _HarborGroundField("Static contact mask", 2D) = "black" {}
        [HideInInspector] _HarborGroundUV("Static contact coordinates", Vector) = (0,0,0,0)
        [HideInInspector] _HarborGroundFieldEnabled("Static contact enabled", Float) = 0
        _LeafTransmission("Thin plant tissue transmission", Range(0,1)) = 0
        [NoScaleOffset] _WorkshopGrain("Timber / terracotta / plaster / canvas", 2D) = "gray" {}
        [HideInInspector] _HarborPigmentMin("Pigment lower bound and role", Vector) = (0,0,0,0)
        [HideInInspector] _HarborPigmentMax("Pigment upper bound", Vector) = (0,0,0,0)
        [HideInInspector] _HarborEnamelCoat("Glazed coating", Range(0,1)) = 0
        [HideInInspector] _HarborGlaze("Glaze strength and roughness", Vector) = (0,0,0,0)
        [HideInInspector] _HarborWindowGlow("Lit window strength", Range(0,1)) = 0
        [HideInInspector] _HarborLampGlow("Lantern glass emission", Range(0,1)) = 0
        [HideInInspector] _HarborDetailClass("Surface grain class", Float) = 0
        [HideInInspector] _HarborCharacterResponse("Character fill mask", Range(0,1)) = 0
        [HideInInspector] _HarborPortraitLayout("Portrait material layout", Float) = 0
        [HideInInspector] _HarborProfileFinish("Profile-controlled finish", Range(0,1)) = 0
        [HideInInspector] _HarborWorkshopFinish("Workshop surface finish", Float) = 0
        [HideInInspector] _HarborFinishCount("Finish pigment count", Float) = 0
    }
    SubShader
    {
        Tags { "RenderPipeline"="UniversalPipeline" "RenderType"="Opaque" "Queue"="Geometry" }
        Cull [_Cull]

        HLSLINCLUDE
        #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Core.hlsl"
        #include "Packages/com.unity.render-pipelines.core/ShaderLibrary/Color.hlsl"
        CBUFFER_START(UnityPerMaterial)
            half4 _BaseColor;
            float _Cull;
            float _LeafTransmission, _HarborSeasonalLeaves, _HarborWetFurrows;
            float _HarborFinishCount, _HarborCameraOccluder, _HarborDirtTrail;
            float _HarborEnamelCoat, _HarborGroundFieldEnabled;
            float4 _HarborGroundUV, _HarborGlaze, _HarborSnowSurface;
            float _HarborCharacterResponse, _HarborProfileFinish, _HarborDetailClass, _HarborPortraitLayout;
            float _HarborWorkshopFinish, _HarborWindowGlow, _HarborLampGlow;
            float4 _HarborPigmentMin, _HarborPigmentMax;
            float4 _HarborFinishPalette[12];
        CBUFFER_END
        float _HarborBaseLight, _HarborWetDetail;
        float4 _HarborSeasonLeaves, _HarborSeasonGrass;

        #include "HarborSceneLook.hlsl"
        #include "Canopy/CrownMotion.hlsl"
        #include "BorderPlantWind.hlsl"
        #include "HarborForegroundCutaway.hlsl"
        ENDHLSL

        Pass
        {
            Name "Forward"
            Tags { "LightMode"="UniversalForward" }
            HLSLPROGRAM
            #pragma vertex PaintVertex
            #pragma shader_feature_local_vertex _ HARBOR_BORDER_WIND
            #pragma fragment PaintFragment
            #pragma shader_feature_local _ HARBOR_WORKSHOP_UV
            #pragma shader_feature_local _ HARBOR_THIN_LEAF
            #pragma multi_compile_local _ HARBOR_CROWN_SPEC HARBOR_CROWN_VIBE
            #pragma multi_compile_local _ HARBOR_CAMERA_CUTAWAY
            #pragma multi_compile_local_fragment _ HARBOR_PORTRAIT_VIBE HARBOR_PORTRAIT_SPEC
            // Candidate coordinates are measured in the upright crown frame in metres.
            // Match conversions of their normals to that frame across FBX import axes.
            #define TransformWorldToObjectNormal HarborWorldToCrown
            #define TransformObjectToWorldNormal HarborCrownToWorld
            #if defined(HARBOR_CROWN_SPEC)
                #include "Canopy/Spec.hlsl"
            #elif defined(HARBOR_CROWN_VIBE)
                #include "Canopy/Vibe.hlsl"
            #endif
            #undef TransformWorldToObjectNormal
            #undef TransformObjectToWorldNormal
            #pragma multi_compile _ _MAIN_LIGHT_SHADOWS _MAIN_LIGHT_SHADOWS_CASCADE _MAIN_LIGHT_SHADOWS_SCREEN
            #pragma multi_compile_fragment _ _SHADOWS_SOFT
            #pragma multi_compile _ _ADDITIONAL_LIGHTS _CLUSTER_LIGHT_LOOP
            #pragma multi_compile_fragment _ _ADDITIONAL_LIGHT_SHADOWS
            #pragma multi_compile_fragment _ _SCREEN_SPACE_OCCLUSION
            #pragma multi_compile_fog
            #include "Packages/com.unity.render-pipelines.universal/ShaderLibrary/Lighting.hlsl"
            #include "PlanetVibe.hlsl"
            #include "HarborShelter.hlsl"
            #include "Winter/HarborWinterSurface.hlsl"
            #if !defined(HARBOR_CROWN_SPEC) && !defined(HARBOR_CROWN_VIBE)
                #if defined(HARBOR_PORTRAIT_VIBE)
                    #define HARBOR_PORTRAIT_ACTIVE
                    #define HarborPortraitFinish HarborPortraitVibe
                    #include "Portrait/Vibe.hlsl"
                #elif defined(HARBOR_PORTRAIT_SPEC)
                    #define HARBOR_PORTRAIT_ACTIVE
                    #define HarborPortraitFinish HarborPortraitSpec
                    #include "Portrait/Spec.hlsl"
                #endif
            #endif
            float _HarborDaylightPigmentTint, _HarborLightRelief, _HarborNight;
            #include "HarborPracticalLighting.hlsl"
            float _HarborPortraitProbe, _HarborRainRipple, _HarborWorkshopEffects, _HarborWorkshopProbe;
            float _HarborTerrainProbe;
            TEXTURE2D(_HarborGroundField);
            SAMPLER(sampler_HarborGroundField);

            #if defined(HARBOR_WORKSHOP_UV)
                #include "Water/TrailPuddles.hlsl"
                #include "HarborWorkshopFinish.hlsl"
                #include "Glaze/HarborGlaze.hlsl"
                #include "TerrainRelief/HarborGroundFinish.hlsl"
                TEXTURE2D(_WorkshopGrain);
                SAMPLER(sampler_WorkshopGrain);
            #endif

            struct Attributes
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                half4 pigment : COLOR;
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE) || defined(HARBOR_CAMERA_CUTAWAY)
                float4 fruitAttachment : TEXCOORD2;
                #endif
                #if defined(HARBOR_WORKSHOP_UV) || defined(HARBOR_BORDER_WIND)
                float2 uv : TEXCOORD0; // Material UV or branch phase and bend weight.
                #endif
                float2 surfaceTag : TEXCOORD1; // Surface role authored at each face corner.
            };
            struct Varyings
            {
                float4 positionCS : SV_POSITION;
                float3 positionWS : TEXCOORD0;
                half3 normalWS : TEXCOORD1;
                half2 fogAndFruit : TEXCOORD2;
                half3 paint : COLOR;
                half2 materialData : TEXCOORD5; // Surface grain class, authored portrait tag.
                #if defined(HARBOR_THIN_LEAF)
                half transmittance : TEXCOORD7;
                #endif
                #if defined(HARBOR_WORKSHOP_UV)
                float4 workshop : TEXCOORD6;
                #endif
                half4 surface : TEXCOORD4; // metal, glazing, accent pigment, meadow grass
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                float4 crownData : TEXCOORD3;
                #endif
            };

            Varyings PaintVertex(Attributes input)
            {
                Varyings o;
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                o.crownData=float4(HarborRestCoordinates(TransformObjectToWorld(input.positionOS.xyz)),HarborLeafWeight(input.pigment.rgb));
                input.positionOS.xyz=HarborBentPosition(input.positionOS.xyz,input.pigment.rgb,input.fruitAttachment);
                #elif defined(HARBOR_BORDER_WIND)
                input.positionOS.xyz=HarborBorderBentPosition(input.positionOS.xyz,input.uv);
                #endif
                o.positionWS = TransformObjectToWorld(input.positionOS.xyz);
                o.positionCS = TransformWorldToHClip(o.positionWS);
                o.normalWS = TransformObjectToWorldNormal(input.normalOS);
                o.fogAndFruit = half2(ComputeFogFactor(o.positionCS.z), 0);
                #if defined(HARBOR_CAMERA_CUTAWAY)
                o.fogAndFruit.y = input.fruitAttachment.w;
                #endif
                #if defined(HARBOR_WORKSHOP_UV)
                o.workshop = float4(input.uv, input.surfaceTag);
                #endif
                #if defined(HARBOR_THIN_LEAF)
                // The mesh stores thickness in vertex alpha. Stalks, veins and fruit are opaque.
                o.transmittance = (1.0h-input.pigment.a) * _LeafTransmission;
                #endif
                o.surface = 0;
                o.materialData = half2(_HarborDetailClass, input.surfaceTag.x);
                // Match flat, authored corner colors on this material slot before decoding sRGB.
                // The same teal paint on a farmer or plant has no entries in its palette.
                half finishEnabled = _HarborProfileFinish > .5 ? _HarborLookSurfaceLight.w : 1.0h;
                bool litGlass = (_HarborWindowGlow + _HarborLampGlow) * _HarborNight > .001h;
                bool practicalFinish = _HarborPracticalMode > .5 && _HarborNight > .01h;
                UNITY_BRANCH if (_HarborFinishCount > 0 && finishEnabled > .001h &&
                    (_HarborLookFinish.x + _HarborLookFinish.y > 0 || litGlass || practicalFinish))
                {
                    [unroll] for (int k = 0; k < 12; k++)
                    {
                        float4 swatch = _HarborFinishPalette[k];
                        float3 delta = abs(input.pigment.rgb - swatch.rgb);
                        float hit = step(max(delta.x, max(delta.y, delta.z)), .006);
                        half wood = step(1.5, swatch.w);
                        o.surface.xy = max(o.surface.xy, hit * (1.0h - wood) * saturate(float2(swatch.w, -swatch.w)));
                        o.materialData.x = lerp(o.materialData.x, 2.0h, hit * wood);
                    }
                }
                UNITY_BRANCH if (_HarborPigmentMin.w > 0)
                {
                    float3 margin = min(input.pigment.rgb - _HarborPigmentMin.rgb, _HarborPigmentMax.rgb - input.pigment.rgb);
                    half inside = step(-.002, min(margin.r, min(margin.g, margin.b)));
                    o.surface.zw = inside * saturate(float2(2.0 - _HarborPigmentMin.w, _HarborPigmentMin.w - 1.0));
                }
                o.paint = input.pigment.rgb * _BaseColor.rgb;
                #ifndef UNITY_COLORSPACE_GAMMA
                    // The workshop exports sRGB vertex paint. Unity already uploads
                    // a ShaderLab Color property in the project's working space.
                    if (_HarborBaseLight < .5)
                        o.paint = SRGBToLinear(input.pigment.rgb) * _BaseColor.rgb;
                    else
                        o.paint = SRGBToLinear(o.paint);
                #endif
                // Model paint identifies leaves and meadow grass before lighting. Fruit, wood and crop colors stay authored.
                if (_HarborSeasonGrass.w > .5h)
                {
                    half leaf = _HarborSeasonalLeaves * HarborLeafWeight(input.pigment.rgb);
                    half grass = o.surface.w;
                    o.paint *= 1.0h + leaf*(_HarborSeasonLeaves.rgb-1.0h) + grass*(_HarborSeasonGrass.rgb-1.0h);
                    half frost = saturate(leaf+grass)*saturate(o.normalWS.y)*_HarborSeasonLeaves.w;
                    o.paint = lerp(o.paint,half3(.73h,.81h,.83h),frost);
                }
                return o;
            }

            half4 HarborPortraitRoles(half tag, half skinPigment)
            {
                if (_HarborPortraitLayout < .5h) return 0;
                if (_HarborPortraitLayout < 1.5h)
                    return saturate(1.0h - abs(tag - half4(1, 2, 3, 4)));
                half cloth = saturate(1.0h - abs(tag - 4.0h));
                if (_HarborPortraitLayout < 2.5h) return half4(skinPigment, 0, cloth, 0);
                half fur = .62h * saturate(1.0h - abs(tag - 1.0h))
                         + .48h * saturate(1.0h - abs(tag - 3.0h));
                half cap = saturate(1.0h - abs(tag - 2.0h));
                return half4(0, fur, max(cloth, cap), 0);
            }

            half4 PaintFragment(Varyings i) : SV_Target
            {
                #if defined(HARBOR_CAMERA_CUTAWAY)
                HarborClipForeground(i.positionWS, i.positionCS.xy, i.fogAndFruit.y);
                #endif
                UNITY_BRANCH if (_HarborPortraitProbe > .5)
                {
                    half4 mask = HarborPortraitRoles(i.materialData.y, i.surface.z);
                    return half4(mask.x + mask.w, step(.25h, mask.y) + mask.w, mask.z, 1);
                }
                UNITY_BRANCH if (_HarborTerrainProbe > .5h)
                {
                    #if defined(HARBOR_WORKSHOP_UV)
                    return half4(HarborGroundRoles(i.workshop.z) * step(.5h, _HarborDirtTrail), 1);
                    #else
                    return half4(0, 0, 0, 1);
                    #endif
                }
                #if defined(HARBOR_WORKSHOP_UV)
                half3 groundRoles = HarborGroundRoles(i.workshop.z);
                // Tilled plots share a mesh and use continuous world-space brush coordinates.
                float2 brushUV = (i.workshop.z > 6.5h ? i.positionWS.xz * 1.34 : i.workshop.xy) * .84;
                half4 finishRoles = 0;
                half finishGrain = .5h;
                half glazeGrain = .5h;
                half glazeCoverage = saturate(i.workshop.w * _HarborGlaze.x);
                UNITY_BRANCH if (_HarborWorkshopFinish > .5h && max(_HarborWorkshopEffects, _HarborWorkshopProbe) > .5h)
                    finishRoles = HarborWorkshopRoles(i.workshop.z, i.surface.xy);
                #endif
                UNITY_BRANCH if (_HarborWorkshopProbe > .5h)
                {
                    #if defined(HARBOR_WORKSHOP_UV)
                    if (_HarborWorkshopProbe > 1.5h)
                        return half4(step(.001h, glazeCoverage), 0, 0, 1);
                    return half4(finishRoles.x + finishRoles.y, finishRoles.y + finishRoles.w, finishRoles.z, 1);
                    #else
                    return half4(0, 0, 0, 1);
                    #endif
                }
                #if defined(_MAIN_LIGHT_SHADOWS_SCREEN)
                    float4 shadowCoord = float4(GetNormalizedScreenSpaceUV(i.positionCS), 0, 1);
                #else
                    float4 shadowCoord = TransformWorldToShadowCoord(i.positionWS);
                #endif
                Light sun = GetMainLight(shadowCoord);
                half3 n = normalize(i.normalWS);
                half nl = dot(n, sun.direction);
                half contact = 0;
                UNITY_BRANCH if (_HarborGroundFieldEnabled > .5h)
                {
                    float2 uv = i.positionWS.xz * _HarborGroundUV.xy + _HarborGroundUV.zw;
                    contact = SAMPLE_TEXTURE2D(_HarborGroundField, sampler_HarborGroundField, uv).r;
                    contact *= smoothstep(.28h, .73h, n.y);
                }
                #if defined(HARBOR_WORKSHOP_UV)
                UNITY_BRANCH if (i.workshop.z > .5h)
                {
                    // Mip-filter one linear mask sample. UVs follow each beam and roof slope.
                    // Unclassified faces (including glass/metal) keep their exact base pigment.
                    half4 mask = SAMPLE_TEXTURE2D(_WorkshopGrain, sampler_WorkshopGrain, brushUV);
                    half4 roles = saturate(1.0h - abs(i.workshop.z - half4(1, 2, 3, 4)));
                    half4 mark = (2.0h * mask - 1.0h) * roles;
                    finishGrain = dot(mask, finishRoles);
                    glazeGrain = mask.b;
                    i.paint *= 1.0h + mark.x * half3(.48h, .54h, .57h)
                                   + mark.y * half3(.43h, .60h, .66h)
                                   + mark.z * half3(.14h, .16h, .17h)
                                   + mark.w * half3(.34h, .39h, .44h);
                    // GroundPaint reuses the same linear mask sampler and variant. Its RGB
                    // channels carry worn dirt, mineral wash, and loose earth respectively.
                    half3 ground = (2.0h * mask.rgb - 1.0h) * groundRoles;
                    i.paint *= 1.0h + ground.x * half3(.23h, .30h, .40h)
                                   + ground.y * half3(.38h, .37h, .32h)
                                   + ground.z * half3(.30h, .37h, .47h);
                }
                #else
                half3 groundRoles = 0;
                #endif
                HarborWinterSurface(i.positionWS, n, groundRoles, contact, i.paint, i.surface);
                half3 c;
                UNITY_BRANCH if (_HarborBaseLight > .5)
                {
                    half baseBand = smoothstep(-.11h, .26h, nl);
                    half shade = lerp(.50h, 1.0h, sun.shadowAttenuation) * (.28h + .72h * baseBand);
                    c = i.paint * lerp(half3(.52h,.62h,.64h), half3(1.0h,.98h,.90h), shade);
                    c += i.paint * half3(.062h,.073h,.053h) * saturate(n.y);
                    c *= 1.0h - contact * half3(.34h,.29h,.23h);
                }
                else
                {
                    // One softened terminator stays readable on round fruit and at
                    // the scale of a leaf. Filter small triangles in screen space.
                    bool ready = _HarborLookBand.w > .5;
                    half3 bands = ready ? _HarborLookBand.xyz : half3(.15h,.035h,0);
                    half width = clamp(.8h * fwidth(nl), bands.y, .18h);
                    half band = smoothstep(bands.x - width, bands.x + width, nl);
                    band = lerp(band, saturate(.25h + .75h * nl), bands.z);
                    half visibility = smoothstep(.26h, .97h, sun.shadowAttenuation) * sun.distanceAttenuation;
                    half sky = saturate(n.y * .5h + .5h);
                    half3 groundFill = ready ? _HarborLookGroundFill : half3(.62h,.45h,.46h);
                    half3 skyFill = ready ? _HarborLookSkyFill : half3(.52h,.65h,.92h);
                    half3 sunGain = ready ? _HarborLookDaylight : half3(1.17h,1.055h,.91h);
                    half3 indirect = lerp(groundFill, skyFill, sky);
                    half3 daylight = sunGain * lerp(1.0h.xxx, sun.color, .28h);
                    half3 pigment = max(0, i.paint + (i.paint - Luminance(i.paint)) * (ready ? _HarborLookSaturation - 1.0h : 0));
                    // Keep skin and edible pulp recognizable in cool shadow. The meadow
                    // gain affects only the grass paint; its dirt path and stones stay sunlit.
                    half accent = i.surface.z * _HarborLookAccent.w;
                    indirect = lerp(indirect, _HarborLookAccent.rgb * lerp(.90h, 1.0h, sky), accent);
                    pigment = lerp(pigment, i.paint, accent);
                    pigment = lerp(pigment, i.paint * _HarborLookMeadow.rgb, i.surface.w * _HarborLookMeadow.w);
                    UNITY_BRANCH if (_HarborLookSurfaceLight.x > .001h)
                    {
                        // Clouds filter the key. Keep the penumbra separate from this moving shadow.
                        half skyPenumbra = lerp(.70h, .30h, _HarborLightRelief);
                        visibility = lerp(visibility, .15h + .85h * sun.shadowAttenuation, skyPenumbra);
                        visibility *= HarborCloudTransmission(i.positionWS,HarborCrownSeconds());
                    }
                    half detailClass = i.surface.w > .5h ? 3.0h : i.materialData.x;
                    UNITY_BRANCH if (_HarborLookDetail > 0 && detailClass > .5h && i.surface.x+i.surface.y < .01h)
                        pigment *= HarborMaterialGrain(i.positionWS,n,detailClass);
                    UNITY_BRANCH if (_HarborLookSurfaceLight.y * _HarborCharacterResponse > .001h)
                    {
                        // Keep a softly modelled terminator below the hat. The skin mask is
                        // authored in vertex paint: eye ink and hat straw receive no skin lift.
                        half response = _HarborLookSurfaceLight.y * _HarborCharacterResponse;
                        half skin = i.surface.z;
                        half wrapped = saturate((nl + .52h) / 1.52h);
                        band = lerp(band, wrapped, response * skin);
                        // Broad key from camera left, plus skylight above. The cheek and
                        // the jaw retain a directional form even in complete brim shadow.
                        half3 v = GetWorldSpaceNormalizeViewDir(i.positionWS);
                        half3 key = normalize(-.80h*UNITY_MATRIX_V[0].xyz + .28h*v + half3(0,.43h,0));
                        half faceForm = smoothstep(-.63h,.79h,dot(n,key));
                        half3 faceLight = lerp(half3(.40h,.38h,.40h),daylight,faceForm);
                        half coverage = response * (1.0h - .48h*visibility);
                        indirect = lerp(indirect,faceLight,coverage * lerp(.12h,1.0h,skin));
                    }
                    half shelterLoss = 0;
                    UNITY_BRANCH if (_HarborShelterCount > 0)
                        indirect = HarborShelterFill(i.positionWS, n, indirect, skyFill, _HarborRainRipple, shelterLoss);
                    half directWeight = band * visibility;
                    half screenContact = 0;
                    #if defined(_SCREEN_SPACE_OCCLUSION)
                    UNITY_BRANCH if (_HarborLightRelief > .5h)
                    {
                        AmbientOcclusionFactor ao = GetScreenSpaceAmbientOcclusion(GetNormalizedScreenSpaceUV(i.positionCS));
                        screenContact = (1.0h - ao.indirectAmbientOcclusion) * lerp(.86h,.36h,_HarborCharacterResponse);
                    }
                    #endif
                    half skyContact = max(contact, screenContact);
                    indirect *= 1.0h - skyContact * half3(.53h,.43h,.31h);
                    daylight *= 1.0h - max(contact * .6h, screenContact * .32h) * half3(.53h,.43h,.31h);
                    c = pigment * lerp(indirect, daylight, directWeight);
                    UNITY_BRANCH if (_HarborDaylightPigmentTint > .5)
                        c = HarborPlanetVibe(c, pigment, n, nl, directWeight, visibility, i.surface.w, i.surface.z);

                    // The shoulder, brim and sunward foliage get a narrow painted
                    // edge. Keeping it proportional to pigment preserves the eyes.
                    half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                    #if defined(HARBOR_THIN_LEAF)
                    // A broad forward-scattering lobe picks up sunlight grazing the opposite side.
                    // The direct visibility term includes terrain shadows and the selected style's cloud cover.
                    half facingThrough = smoothstep(-.4h,.64h,dot(-sun.direction,view));
                    half oppositeSide = saturate(.40h - nl*.95h);
                    // The opaque fruit pigment has a gentle continuous diffuse response inside the lit band.
                    // This keeps the rounded shoulders visible without painting stripes around every rib.
                    half fruitForm = lerp(.70h,1.04h,saturate(.32h + .68h*nl));
                    c *= lerp(1.0h,fruitForm,i.surface.z*visibility);
                    half transmitted = i.transmittance * visibility * facingThrough * oppositeSide;
                    c += pigment * daylight * half3(1.14h,1.03h,.72h) * transmitted;
                    #endif
                    half nv = saturate(dot(n,view));
                    half side = nl - dot(n,view) * dot(sun.direction,view);
                    half rim = (1.0h - smoothstep(.10h,.46h,nv)) * smoothstep(.08h,.65h,side);
                    half inkMask = smoothstep(.035h,.18h,Luminance(i.paint));
                    half3 rimColor = ready ? _HarborLookRim : half3(.30h,.23h,.13h);
                    c += pigment * rimColor * (rim * visibility * inkMask);
                    half2 finish = i.surface.xy;
                    #if defined(HARBOR_WORKSHOP_UV)
                    bool glazed = glazeCoverage > .001h && _HarborGlazeMode > .5h;
                    // The authored coat takes over the old pigment-matched metal highlight on glazed faces.
                    finish.x *= 1.0h - (glazed ? glazeCoverage : 0.0h);
                    #endif
                    c = HarborSurfaceFinish(c, pigment, finish, n, view, sun.direction, visibility, _HarborEnamelCoat);
                    #if defined(HARBOR_WORKSHOP_UV)
                    UNITY_BRANCH if (dot(finishRoles, half4(1, 1, 1, 1)) > .001h)
                        c = HarborWorkshopFinish(c, pigment, i.positionWS, i.workshop.xy, n, view, sun.direction,
                                                 daylight, finishRoles, finishGrain, visibility, _HarborRainRipple, shelterLoss);
                    UNITY_BRANCH if (glazed)
                    {
                        HarborGlazeLighting glaze;
                        glaze.normalWS = n;
                        glaze.viewWS = view;
                        glaze.lightWS = sun.direction;
                        glaze.daylight = daylight;
                        glaze.skyColor = lerp(.44h * skyFill, _HarborLookHorizon, .62h);
                        glaze.groundColor = .56h * groundFill;
                        glaze.visibility = visibility;
                        glaze.shelter = shelterLoss;
                        glaze.roughness = saturate(_HarborGlaze.y + .24h * (glazeGrain - .5h));
                        glaze.coverage = glazeCoverage;
                        UNITY_BRANCH if (_HarborGlazeMode > 1.5h)
                            c = HarborGlazeSpec(c, glaze);
                        else
                            c = HarborGlazeVibe(c, glaze);
                    }
                    UNITY_BRANCH if (_HarborTerrainRelief > .5h && _HarborDirtTrail > .5h)
                        c = HarborGroundFinish(c, i.positionWS, brushUV, n, view, sun.direction, daylight,
                                               visibility, groundRoles);
                    #endif
                    #if defined(HARBOR_PORTRAIT_ACTIVE)
                    half4 mask = HarborPortraitRoles(i.materialData.y, i.surface.z);
                    UNITY_BRANCH if (dot(mask, half4(1, 1, 1, 1)) > .001h)
                        c = HarborPortraitFinish(c, pigment, n, view, sun.direction, visibility, _HarborRainRipple, mask);
                    #endif
                }
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                if(i.crownData.w>.001h && _HarborBaseLight<.5)
                {
                    half3 viewDir=GetWorldSpaceNormalizeViewDir(i.positionWS);
                    half3 painted=HarborCrown(i.crownData.xyz,i.positionWS,n,sun.direction,viewDir,i.paint,c,sun.shadowAttenuation,HarborCrownSeconds());
                    // Retain F3's individual leaf strokes while carrying the selected
                    // scene's light through the crown. At zero the original wash is exact.
                    half detail = clamp(Luminance(painted) / max(.008h, Luminance(i.paint)), .48h, 1.40h);
                    painted = lerp(painted, c * detail, _HarborLookFinish.w);
                    c=lerp(c,painted,i.crownData.w);
                }
                #endif
                UNITY_BRANCH if (_HarborWetFurrows * _HarborWetDetail > .5h)
                {
                    // The two grooves match MakeBed. A shallow layer is confined to
                    // their bottoms and breaks up before it reaches the ends of a plot.
                    const float bedSpacing = 1.12;
                    float2 bed = (frac(i.positionWS.xz / bedSpacing) - .5) * bedSpacing;
                    float variation = sin(dot(i.positionWS.xz, float2(3.54, 2.31)));
                    float lane = abs(abs(bed.x) - .135 + .008 * variation);
                    float length = abs(bed.y + .105 * variation);
                    half edge = 1.0h - smoothstep(.022h,.052h,lane);
                    half ends = 1.0h - smoothstep(.17h,.38h,length);
                    half bottom = saturate((.089h - i.positionWS.y) * 64.0h) * saturate(n.y);
                    half water = edge * ends * bottom;
                    half3 view = GetWorldSpaceNormalizeViewDir(i.positionWS);
                    half grazing = Pow4(1.0h - saturate(view.y));
                    half3 sky = lerp(.29h*_HarborLookSkyFill, _HarborLookHorizon, .61h);
                    c = lerp(c*(1-.14h*water), sky, water*(.20h + .38h*grazing));
                }
                #if defined(HARBOR_WORKSHOP_UV)
                // The second UV component distinguishes the lane from other surfaces using the dirt brush.
                UNITY_BRANCH if (_HarborDirtTrail * _HarborTrailWetness > .001 && i.workshop.w > .5)
                    c = HarborWetTrail(c, i.positionWS, GetWorldSpaceNormalizeViewDir(i.positionWS));
                #endif
                c *= 1.0h - .47h * _HarborNight * step(.5h, _HarborBaseLight);
                #if defined(_ADDITIONAL_LIGHTS) || USE_CLUSTER_LIGHT_LOOP
                half lampGloss = saturate(.68h * i.surface.x + .41h * i.surface.y);
                #if defined(HARBOR_WORKSHOP_UV)
                lampGloss = max(lampGloss, .72h * _HarborGlaze.x * saturate(i.workshop.w));
                #endif
                c += HarborPracticalLighting(i.positionWS, i.positionCS, n, i.paint, lampGloss);
                #endif
                half windowLight = saturate(_HarborNight * _HarborWindowGlow * i.surface.y);
                c = lerp(c, half3(.92h, .54h, .21h), windowLight);
                half lanternLight = step(.5h, _HarborPracticalMode) * saturate(_HarborNight * _HarborLampGlow * i.surface.y);
                c = lerp(c, half3(1.12h, .69h, .33h), lanternLight);
                c = HarborAerialPerspective(c, -TransformWorldToView(i.positionWS).z);
                return half4(MixFog(c,i.fogAndFruit.x),1);
            }
            ENDHLSL
        }

        Pass
        {
            Name "ShadowCaster"
            Tags { "LightMode"="ShadowCaster" }
            ZWrite On
            ColorMask 0
            HLSLPROGRAM
            #pragma vertex HarborShadowCasterVertex
            #pragma shader_feature_local_vertex _ HARBOR_BORDER_WIND
            #pragma multi_compile_local_vertex _ HARBOR_CROWN_SPEC HARBOR_CROWN_VIBE
            #pragma fragment ShadowPassFragment
            #pragma multi_compile_vertex _ _CASTING_PUNCTUAL_LIGHT_SHADOW
            #include "Packages/com.unity.render-pipelines.universal/Shaders/ShadowCasterPass.hlsl"
            struct HarborPassInput
            {
                float4 positionOS : POSITION;
                float3 normalOS : NORMAL;
                float2 uv : TEXCOORD0;
                half4 pigment : COLOR;
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                float4 fruitAttachment : TEXCOORD2;
                #endif
            };
            Varyings HarborShadowCasterVertex(HarborPassInput input)
            {
                Attributes data=(Attributes)0;
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                input.positionOS.xyz=HarborBentPosition(input.positionOS.xyz,input.pigment.rgb,input.fruitAttachment);
                #elif defined(HARBOR_BORDER_WIND)
                input.positionOS.xyz=HarborBorderBentPosition(input.positionOS.xyz,input.uv);
                #endif
                data.positionOS=input.positionOS;
                data.texcoord=input.uv;
                data.normalOS=input.normalOS;
                return ShadowPassVertex(data);
            }
            ENDHLSL
        }
        Pass
        {
            Name "DepthOnly"
            Tags { "LightMode"="DepthOnly" }
            ZWrite On
            ColorMask R
            HLSLPROGRAM
            #pragma vertex HarborDepthOnlyVertex
            #pragma shader_feature_local_vertex _ HARBOR_BORDER_WIND
            #pragma multi_compile_local_vertex _ HARBOR_CROWN_SPEC HARBOR_CROWN_VIBE
            #pragma multi_compile_local _ HARBOR_CAMERA_CUTAWAY
            #pragma fragment HarborDepthOnlyFragment
            struct HarborDepthInput
            {
                float4 positionOS : POSITION;
                float2 uv : TEXCOORD0;
                half4 pigment : COLOR;
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE) || defined(HARBOR_CAMERA_CUTAWAY)
                float4 fruitAttachment : TEXCOORD2;
                #endif
            };
            struct HarborDepthVaryings
            {
                float4 positionCS : SV_POSITION;
                #if defined(HARBOR_CAMERA_CUTAWAY)
                float3 positionWS : TEXCOORD0;
                half cutawayFruit : TEXCOORD1;
                #endif
            };
            HarborDepthVaryings HarborDepthOnlyVertex(HarborDepthInput input)
            {
                #if defined(HARBOR_CROWN_SPEC) || defined(HARBOR_CROWN_VIBE)
                input.positionOS.xyz=HarborBentPosition(input.positionOS.xyz,input.pigment.rgb,input.fruitAttachment);
                #elif defined(HARBOR_BORDER_WIND)
                input.positionOS.xyz=HarborBorderBentPosition(input.positionOS.xyz,input.uv);
                #endif
                HarborDepthVaryings output;
                output.positionCS=TransformObjectToHClip(input.positionOS.xyz);
                #if defined(HARBOR_CAMERA_CUTAWAY)
                output.positionWS=TransformObjectToWorld(input.positionOS.xyz);
                output.cutawayFruit=input.fruitAttachment.w;
                #endif
                return output;
            }
            half HarborDepthOnlyFragment(HarborDepthVaryings input) : SV_TARGET
            {
                #if defined(HARBOR_CAMERA_CUTAWAY)
                HarborClipForeground(input.positionWS, input.positionCS.xy, input.cutawayFruit);
                #endif
                return input.positionCS.z;
            }
            ENDHLSL
        }
    }
}
