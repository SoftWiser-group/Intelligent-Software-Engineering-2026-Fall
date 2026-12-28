using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    [Serializable]
    public sealed class HarborLookProfile
    {
        public string id, label, description;
        public Vector3 sky, ambient, sun;
        public float sunIntensity, shadowStrength;
        // RGB light multipliers are in working space. Water palette entries are artist sRGB.
        public Vector3 skyFill, groundFill, daylight, rim, waterDeep, waterShore, waterGlint;
        public bool overrideSunAngles;
        public bool daylightPigmentTint;
        public Vector2 sunAngles;
        public float cloudShadow, characterFill, waterFresnel, materialResponse, surfaceDetail;
        public float terminator, softness, continuousDiffuse, saturation, crownRelight;
        public Vector2 reliefDiffuse; // Clear and overcast normal response.
        public float reliefCloudShadow, reliefSurfaceDetail;
        public float metalReflection, glassReflection, reflectionSharpness;
        public Vector3 accentFill, meadowGain;
        public float accentStrength, meadowStrength;
        public Vector2 waterStrokeScale;
        public float waterSwell, waterCrest, hazeStart, hazeEnd, hazeAmount;
        public HarborGradeSettings grade;
    }

    internal enum HarborLightTreatment { Original, Vibe, Spec }

    internal struct HarborLightFrame
    {
        public Quaternion SunRotation;
        public Color SunColor, Ambient;
        public float SunIntensity, ShadowStrength, Softness, Terminator, ContinuousDiffuse;
        public float CharacterFill, CrownRelight, CloudShadow, HazeStart, HazeAmount;
        public Vector3 SkyFill, GroundFill, Daylight, Rim;
    }

    public static class HarborSceneLooks
    {
        [Serializable]
        sealed class Surface
        {
            public string model, node, paintMaterial;
            public int slot;
            public float enamelCoat, characterResponse, snowline;
            public int winterReceiver;
            public float glazeStrength, glazeRoughness, windowGlow, lampGlow;
            public bool seasonalLeaves;
            public bool profileFinish;
            public bool workshopFinish;
            public string[] metal, glass, wood, accents, grass;
            public bool shoreReflection;
            public int detailClass, cameraOccluder, portraitLayout;
            [NonSerialized] public Material template;
            [NonSerialized] public Dictionary<Material, Material> paintedMaterials;
        }

        [Serializable]
        sealed class Catalog
        {
            public HarborLookProfile[] looks;
            public Surface[] surfaces;
        }

        static Catalog catalog;
        static readonly Dictionary<(string model, string node, int slot), Surface> surfaces = new();
        static Camera view;
        static HarborColorGrade colorGrade;
        static Light sunlight;
        static Quaternion sceneSunRotation;
        static HarborLookProfile current;
        static bool raining, relief, cottageInterior;
        static float farmTime = -1f;
        static CharacterFinishMode characterFinish;
        static readonly int LightRelief = Shader.PropertyToID("_HarborLightRelief");
        static int seasonIndex=-1;
        static Texture2D surfaceGrain;
        // In a downward orthographic shot, protect the playable ground in the centre of
        // the image. The extra distance behind it gives the river and tree line room to recede.
        const float RainHazeStart = .75f;
        const float RainHazeEnd = 9f;
        internal static readonly int AerialHaze = Shader.PropertyToID("_HarborLookHaze");
        internal static readonly int DaylightPigmentTint = Shader.PropertyToID("_HarborDaylightPigmentTint");
        internal static Vector4 CameraDepthHaze { get; private set; }
        internal static readonly int RainRipple = Shader.PropertyToID("_HarborRainRipple");
        internal static readonly int WetFurrowDetail = Shader.PropertyToID("_HarborWetDetail");
        internal static readonly int BorderWind = Shader.PropertyToID("_HarborBorderWind");
        internal static readonly int BorderSeconds = Shader.PropertyToID("_HarborBorderSeconds");

        static Catalog Load()
        {
            if (catalog != null) return catalog;
            var asset = Resources.Load<TextAsset>("SceneLooks");
            if (!asset) throw new InvalidOperationException("Missing SceneLooks.json");
            var loaded = JsonUtility.FromJson<Catalog>(asset.text);
            if (loaded?.looks == null || loaded.looks.Length == 0 || loaded.looks[0].id != "storybook")
                throw new InvalidOperationException("SceneLooks requires a storybook default");
            foreach (var surface in loaded.surfaces)
                surfaces.Add((surface.model, surface.node, surface.slot), surface);
            return catalog = loaded;
        }

        public static IReadOnlyList<HarborLookProfile> All => Load().looks;
        public static HarborLookProfile Current => current ?? Load().looks[0];
        internal static HarborLightTreatment LightTreatment { get; private set; }

        internal static void SetLightTreatment(HarborLightTreatment treatment)
        {
            if (LightTreatment == treatment) return;
            LightTreatment = treatment;
            UploadLighting(Current);
        }

        internal static void SetCharacterFinish(CharacterFinishMode mode)
        {
            if (characterFinish == mode) return;
            characterFinish = mode;
            foreach (var surface in surfaces.Values)
            {
                if (surface.portraitLayout == 0 || surface.paintedMaterials == null) continue;
                foreach (var material in surface.paintedMaterials.Values)
                    if (material) ApplyCharacterFinish(material);
            }
        }

        static void ApplyCharacterFinish(Material material)
        {
            CoreUtils.SetKeyword(material, "HARBOR_PORTRAIT_VIBE", characterFinish == CharacterFinishMode.Vibe);
            CoreUtils.SetKeyword(material, "HARBOR_PORTRAIT_SPEC", characterFinish == CharacterFinishMode.Spec);
        }

        static HarborPracticalLighting practicalLights;
        static HarborNightGlow nightGlow;

        internal static void Initialize(Camera sceneCamera, Light sceneSun, HarborPracticalLighting scenePracticals)
        {
            view = sceneCamera;
            colorGrade = view.gameObject.AddComponent<HarborColorGrade>();
            colorGrade.Initialize(view);
            sunlight = sceneSun;
            practicalLights = scenePracticals;
            nightGlow = HarborNightGlow.For(sceneCamera);
            RenderPipelineManager.beginCameraRendering -= BeforeCameraRenders;
            RenderPipelineManager.beginCameraRendering += BeforeCameraRenders;
            sceneSunRotation = sceneSun ? sceneSun.transform.rotation : Quaternion.identity;
            current = null;
            raining = false;
            relief = false;
            cottageInterior = false;
            farmTime = -1f;
            Shader.SetGlobalFloat(LightRelief, 0);
            LightTreatment = HarborLightTreatment.Original;
            Shader.SetGlobalFloat(WetFurrowDetail, 1);
            Shader.SetGlobalFloat(BorderSeconds, -1);
            seasonIndex=-1; SetSeason(1);
            Apply(Load().looks[0].id);
        }

        public static bool Apply(string id)
        {
            var look = Array.Find(Load().looks, entry => entry.id == id);
            if (look == null) return false;
            if (current == look) return true;
            current = look;
            if (colorGrade) colorGrade.Apply(look.grade);
            UploadLighting(look);
            return true;
        }

        internal static void SyncCameraPostProcessing() => colorGrade.SyncCamera();

        internal static void SetColorGradeEnabled(bool enabled) => colorGrade.SetEnabled(enabled);

        public static void SetSeason(int day)
        {
            var date=FarmCalendar.On(day);
            if(date.Index==seasonIndex)return;
            seasonIndex=date.Index;
            var leaves=date.FoliageGain;
            var grass=date.MeadowGain;
            Shader.SetGlobalVector("_HarborSeasonLeaves",new Vector4(leaves.x,leaves.y,leaves.z,date.Frost));
            Shader.SetGlobalVector("_HarborSeasonGrass",new Vector4(grass.x,grass.y,grass.z,1));
        }

        public static void SetRain(bool active)
        {
            if (raining == active) return;
            raining = active;
            UploadLighting(Current);
        }

        internal static void SetCottageInterior(bool active)
        {
            if (cottageInterior == active) return;
            cottageInterior = active;
            UploadLighting(Current);
        }

        internal static void SetRelief(bool enabled)
        {
            if (relief == enabled) return;
            relief = enabled;
            Shader.SetGlobalFloat(LightRelief, enabled ? 1 : 0);
            UploadLighting(Current);
        }

        internal static void SetFarmTime(float minute)
        {
            if (farmTime == minute) return;
            farmTime = minute;
            UploadLighting(Current);
        }

        static void UploadLighting(HarborLookProfile look)
        {
            // Cloud cover softens the key and cools it towards skylight. Start from the
            // selected palette every time, so cycling looks in a shower preserves the weather.
            Shader.SetGlobalFloat(RainRipple, raining ? 1 : 0);
            Shader.SetGlobalFloat(BorderWind, raining ? 1.6f : 1f);
            var sky = ColorOf(look.sky);
            var sunColor = ColorOf(look.sun);
            var ambient = ColorOf(look.ambient);
            var skyFill = look.skyFill;
            var groundFill = look.groundFill;
            var daylight = look.daylight;
            var deep = look.waterDeep;
            var shore = look.waterShore;
            if (raining)
            {
                sky = Color.Lerp(sky, new Color(.46f, .55f, .64f), .64f);
                ambient = Color.Lerp(ambient, new Color(.66f, .75f, .84f), .50f);
                sunColor = Color.Lerp(sunColor, new Color(.82f, .89f, .99f), .73f);
                skyFill = Vector3.Lerp(skyFill, new Vector3(.63f, .71f, .80f), .33f);
                groundFill = Vector3.Lerp(groundFill, new Vector3(.54f, .61f, .66f), .29f);
                daylight = Vector3.Scale(daylight, new Vector3(.65f, .76f, .92f));
                deep = Vector3.Lerp(deep, new Vector3(.27f, .40f, .50f), .38f);
                shore = Vector3.Lerp(shore, new Vector3(.42f, .56f, .62f), .42f);
            }
            var light = new HarborLightFrame
            {
                SunRotation = look.overrideSunAngles
                    ? Quaternion.Euler(look.sunAngles.x, look.sunAngles.y, 0) : sceneSunRotation,
                SunColor = sunColor,
                Ambient = ambient,
                SunIntensity = look.sunIntensity * (raining ? .72f : 1f),
                ShadowStrength = look.shadowStrength * (raining ? .46f : 1f),
                Softness = raining ? Mathf.Max(.075f, look.softness) : look.softness,
                Terminator = look.terminator,
                ContinuousDiffuse = look.continuousDiffuse,
                CharacterFill = look.characterFill,
                CrownRelight = raining ? Mathf.Lerp(look.crownRelight, 1f, .77f) : look.crownRelight,
                CloudShadow = look.cloudShadow * (raining ? .30f : 1f),
                HazeStart = raining ? look.hazeStart - 4f : look.hazeStart,
                HazeAmount = raining ? Mathf.Lerp(look.hazeAmount, .46f, .53f) : look.hazeAmount,
                SkyFill = skyFill,
                GroundFill = groundFill,
                Daylight = daylight,
                Rim = look.rim * (raining ? .55f : 1f)
            };
            switch (LightTreatment)
            {
                case HarborLightTreatment.Vibe:
                    VibeHarborLight.Apply(ref light, look, raining);
                    break;
                case HarborLightTreatment.Spec:
                    SpecHarborLight.Apply(ref light, look, raining);
                    break;
            }

            if (relief && raining)
            {
                // A broad overcast key still separates an upward roof from the shade under its eaves.
                if (look.id == "storybook" && LightTreatment == HarborLightTreatment.Spec)
                    light.SunRotation = Quaternion.Euler(53f, 66f, 0f);
                light.ContinuousDiffuse = Mathf.Max(light.ContinuousDiffuse, .42f);
                light.ShadowStrength = Mathf.Max(light.ShadowStrength, Mathf.Min(.52f, look.shadowStrength * .69f));
                light.SkyFill = Vector3.Scale(light.SkyFill, new Vector3(.84f, .90f, .97f));
                light.GroundFill = Vector3.Scale(light.GroundFill, new Vector3(.75f, .83f, .96f));
                light.Daylight = Vector3.Scale(light.Daylight, new Vector3(1.12f, 1.085f, 1.025f));
            }
            else if (relief)
            {
                light.SkyFill = Vector3.Scale(light.SkyFill, new Vector3(.86f, .91f, .98f));
                light.GroundFill = Vector3.Scale(light.GroundFill, new Vector3(.85f, .92f, .99f));
                light.Daylight = Vector3.Scale(light.Daylight, new Vector3(1.042f, 1.022f, 1f));
            }

            float surfaceDetail = look.surfaceDetail;
            if (relief)
            {
                light.CloudShadow = Mathf.Max(light.CloudShadow, look.reliefCloudShadow * (raining ? .30f : 1f));
                surfaceDetail = Mathf.Max(surfaceDetail, look.reliefSurfaceDetail);
                float diffuse = raining ? look.reliefDiffuse.y : look.reliefDiffuse.x;
                if (diffuse > 0f)
                {
                    light.ContinuousDiffuse = Mathf.Max(light.ContinuousDiffuse, diffuse);
                    light.CharacterFill *= raining ? .62f : .56f;
                    light.GroundFill = Vector3.Scale(light.GroundFill, new Vector3(.76f, .84f, .98f));
                    light.Daylight = Vector3.Scale(light.Daylight, new Vector3(1.17f, 1.13f, 1.08f));
                    if (raining) light.ShadowStrength = Mathf.Max(light.ShadowStrength, .52f);
                }
            }

            var glint = look.waterGlint * (raining ? .68f : 1f);
            float night = farmTime < 0 ? 0 : HarborDayNightLighting.Apply(farmTime, raining, ref light,
                ref sky, ref deep, ref shore, ref glint);
            if (cottageInterior)
            {
                float day = 1f - night;
                light.Daylight = Vector3.Scale(light.Daylight,
                    Vector3.Lerp(Vector3.one, new Vector3(.68f, .72f, .79f), day));
                light.SkyFill = Vector3.Scale(light.SkyFill,
                    Vector3.Lerp(Vector3.one, new Vector3(.91f, .94f, .99f), day));
                light.GroundFill *= Mathf.Lerp(1f, .95f, day);
                light.CloudShadow *= .10f;
            }
            if (colorGrade) colorGrade.SetWeather(raining, night);
            NightAmount = night;
            Shader.SetGlobalFloat("_HarborNight", night);
            practicalLights?.SetNight(night);
            if (nightGlow) nightGlow.SetNight(night, raining);

            OutdoorSky = sky;
            if (view) view.backgroundColor = sky;
            if (sunlight)
            {
                sunlight.transform.rotation = light.SunRotation;
                sunlight.color = light.SunColor;
                Shader.SetGlobalVector("_HarborLookSunDirection", -sunlight.transform.forward);
                sunlight.intensity = light.SunIntensity;
                sunlight.shadowStrength = light.ShadowStrength;
            }
            RenderSettings.ambientLight = light.Ambient;
            Shader.SetGlobalVector("_HarborLookBand", new Vector4(light.Terminator, light.Softness, light.ContinuousDiffuse, 1));
            Shader.SetGlobalVector("_HarborLookSkyFill", light.SkyFill);
            Shader.SetGlobalVector("_HarborLookGroundFill", light.GroundFill);
            Shader.SetGlobalVector("_HarborLookDaylight", light.Daylight);
            Shader.SetGlobalVector("_HarborLookRim", light.Rim);
            Shader.SetGlobalVector("_HarborLookFinish", new Vector4(look.metalReflection, look.glassReflection, look.reflectionSharpness, light.CrownRelight));
            Shader.SetGlobalVector("_HarborLookSurfaceLight", new Vector4(
                light.CloudShadow, light.CharacterFill,
                look.waterFresnel * (raining ? .53f : 1f), look.materialResponse));
            Shader.SetGlobalFloat("_HarborLookDetail", surfaceDetail);
            Shader.SetGlobalFloat(DaylightPigmentTint, look.daylightPigmentTint ? 1 : 0);
            if (surfaceDetail > 0 && !surfaceGrain)
            {
                surfaceGrain = Resources.Load<Texture2D>("HarborArt/SurfaceGrain");
                if (!surfaceGrain) throw new InvalidOperationException("Missing surface grain map");
                Shader.SetGlobalTexture("_HarborSurfaceGrain", surfaceGrain);
            }
            Shader.SetGlobalFloat("_HarborLookSaturation", look.saturation * (raining ? .94f : 1f));
            Shader.SetGlobalVector("_HarborLookAccent", new Vector4(look.accentFill.x, look.accentFill.y, look.accentFill.z, look.accentStrength));
            Shader.SetGlobalVector("_HarborLookMeadow", new Vector4(look.meadowGain.x, look.meadowGain.y, look.meadowGain.z, look.meadowStrength));
            Shader.SetGlobalVector("_HarborLookWaterDeep", deep);
            Shader.SetGlobalVector("_HarborLookWaterShore", shore);
            Shader.SetGlobalVector("_HarborLookWaterGlint", glint);
            Shader.SetGlobalVector("_HarborLookWaterShape", new Vector4(look.waterStrokeScale.x, look.waterStrokeScale.y, look.waterSwell, look.waterCrest));
            Shader.SetGlobalVector("_HarborLookHorizon", QualitySettings.activeColorSpace == ColorSpace.Linear ? sky.linear : sky);
            CameraDepthHaze = new Vector4(light.HazeStart,
                1f / Mathf.Max(.01f, look.hazeEnd - light.HazeStart), light.HazeAmount, 0);
            UploadHaze(view);
        }

        static void BeforeCameraRenders(ScriptableRenderContext context, Camera camera)
        {
            if (raining && view) UploadHaze(camera);
        }

        static void UploadHaze(Camera camera)
        {
            var haze = CameraDepthHaze;
            if (raining && camera && camera == view && camera.orthographic)
            {
                var lens = camera.transform;
                float down = -lens.forward.y;
                if (down > .12f && lens.position.y > 0f)
                {
                    haze.x = lens.position.y / down + RainHazeStart;
                    haze.y = 1f / (RainHazeEnd - RainHazeStart);
                }
            }
            Shader.SetGlobalVector(AerialHaze, haze);
        }

        internal static Color OutdoorSky { get; private set; }
        internal static float NightAmount { get; private set; }
        internal static float FarmMinute => farmTime;
        internal static bool Raining => raining;

        static Color ColorOf(Vector3 rgb) => new(rgb.x, rgb.y, rgb.z, 1);

        // FBX parts share one pigment material. A bounded palette labels only explicitly
        // authored faces; all other pigments (including the stew inside the pot) stay matte.
        public static void BindSurface(string model, Renderer renderer, Material paint)
        {
            var mesh = renderer is SkinnedMeshRenderer skin ? skin.sharedMesh : renderer.GetComponent<MeshFilter>()?.sharedMesh;
            int slots = mesh ? mesh.subMeshCount : 1;
            if (slots == 1)
            {
                renderer.sharedMaterial = MaterialFor(model, renderer.name, 0, paint);
                // Leave one full gust of margin around the FBX's rest bounds.
                if (renderer.sharedMaterial.IsKeywordEnabled("HARBOR_BORDER_WIND"))
                {
                    var bounds = renderer.localBounds;
                    var scale = renderer.transform.lossyScale;
                    const float fullMargin = .30f;
                    bounds.Expand(new Vector3(fullMargin / Mathf.Abs(scale.x),
                        fullMargin / Mathf.Abs(scale.y), fullMargin / Mathf.Abs(scale.z)));
                    renderer.localBounds = bounds;
                }
                return;
            }
            var materials = new Material[slots];
            for (int slot = 0; slot < slots; slot++)
                materials[slot] = MaterialFor(model, renderer.name, slot, paint);
            renderer.sharedMaterials = materials;
        }

        internal static bool ReflectsInShore(string model, string node)
        {
            Load();
            return (surfaces.TryGetValue((model, node, 0), out var surface) ||
                surfaces.TryGetValue((model, "", 0), out surface)) && surface.shoreReflection;
        }

        public static Material MaterialFor(string model, string node, int slot, Material paint)
        {
            Load();
            if (!surfaces.TryGetValue((model, node, slot), out var surface) &&
                !surfaces.TryGetValue((model, "", slot), out surface)) return paint;
            if (!string.IsNullOrEmpty(surface.paintMaterial))
            {
                if (!surface.template) surface.template = Resources.Load<Material>("HarborArt/" + surface.paintMaterial);
                if (!surface.template) throw new InvalidOperationException("Missing paint material " + surface.paintMaterial);
                paint = surface.template;
            }
            surface.paintedMaterials ??= new Dictionary<Material, Material>();
            if (surface.paintedMaterials.TryGetValue(paint,out var cached) && cached) return cached;
            const int capacity = 12; // Matches the vertex palette in HarborPaint.shader.
            var palette = new Vector4[capacity];
            int count = 0;
            void Add(string[] colors, float role)
            {
                if (colors == null) return;
                foreach (string hex in colors)
                {
                    if (count >= capacity || !ColorUtility.TryParseHtmlString("#" + hex, out var swatch))
                        throw new InvalidOperationException("Invalid finish palette for " + node);
                    palette[count++] = new Vector4(swatch.r, swatch.g, swatch.b, role);
                }
            }
            Add(surface.metal, 1);
            Add(surface.glass, -1);
            Add(surface.wood, 2);

            var material = new Material(paint) { name = model + "/" + node + " finishes" };
            material.SetFloat("_HarborDetailClass", surface.detailClass);
            material.SetFloat(HarborForegroundCutaway.Occluder, surface.cameraOccluder);
            material.SetFloat("_HarborSeasonalLeaves",surface.seasonalLeaves?1f:0f);
            material.SetVector("_HarborSnowSurface", new Vector4(surface.winterReceiver, surface.snowline, 0, 0));
            material.SetFloat("_HarborCharacterResponse", Mathf.Clamp01(surface.characterResponse));
            material.SetFloat("_HarborPortraitLayout", surface.portraitLayout);
            if (surface.portraitLayout != 0) ApplyCharacterFinish(material);
            material.SetFloat("_HarborProfileFinish", surface.profileFinish ? 1 : 0);
            material.SetFloat("_HarborWorkshopFinish", surface.workshopFinish ? 1 : 0);
            material.SetVectorArray("_HarborFinishPalette", palette);
            material.SetFloat("_HarborFinishCount", count);
            material.SetFloat("_HarborEnamelCoat", Mathf.Clamp01(surface.enamelCoat));
            material.SetFloat("_HarborWindowGlow", Mathf.Clamp01(surface.windowGlow));
            material.SetFloat("_HarborLampGlow", Mathf.Clamp01(surface.lampGlow));
            material.SetVector("_HarborGlaze", new Vector4(Mathf.Clamp01(surface.glazeStrength),
                Mathf.Clamp01(surface.glazeRoughness), 0, 0));
            // A single tight RGB box encloses the authored pigments on each mesh.
            // Imported materials and the orchard's three keyword variants copy these
            // ordinary vector properties, including the original single-draw fruit mesh.
            bool accent = surface.accents != null && surface.accents.Length > 0;
            var pigments = accent ? surface.accents : surface.grass;
            if (pigments != null && pigments.Length > 0)
            {
                Vector3 minimum = Vector3.one, maximum = Vector3.zero;
                foreach (string hex in pigments)
                {
                    if (!ColorUtility.TryParseHtmlString("#" + hex, out var swatch))
                        throw new InvalidOperationException("Invalid pigment for " + model);
                    var rgb = new Vector3(swatch.r, swatch.g, swatch.b);
                    minimum = Vector3.Min(minimum, rgb);
                    maximum = Vector3.Max(maximum, rgb);
                }
                float role = accent ? 1f : 2f;
                material.SetVector("_HarborPigmentMin", new Vector4(minimum.x, minimum.y, minimum.z, role));
                material.SetVector("_HarborPigmentMax", maximum);
            }
            return surface.paintedMaterials[paint] = material;
        }
    }
}
