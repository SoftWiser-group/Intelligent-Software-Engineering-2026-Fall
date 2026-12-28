using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal enum HarborPracticalMode { Off, Vibe, Spec }

    internal sealed class HarborPracticalLighting
    {
        [Serializable]
        sealed class Layout
        {
            public Fixture[] fixtures;
        }

        [Serializable]
        sealed class Fixture
        {
            public string id;
            public Vector3 position, direction;
            public float range, intensity, cone, innerCone;
        }

        readonly (Light light, float intensity)[] lights;
        readonly Dictionary<Light, float> gardenLamps = new();
        HarborPracticalMode mode;
        float night;
        static readonly int ShaderMode = Shader.PropertyToID("_HarborPracticalMode");

        internal HarborPracticalMode Mode
        {
            get => mode;
            set
            {
                mode = value;
                Shader.SetGlobalFloat(ShaderMode, (float)mode);
                SetNight(night);
            }
        }

        internal HarborPracticalLighting(Func<Vector3, Transform> createLantern)
        {
            var asset = Resources.Load<TextAsset>("HarborNightLights");
            if (!asset) throw new InvalidOperationException("Missing HarborNightLights");
            var fixtures = JsonUtility.FromJson<Layout>(asset.text).fixtures;
            lights = new (Light, float)[fixtures.Length];
            int shadowTier = Application.isMobilePlatform
                ? UniversalAdditionalLightData.AdditionalLightsShadowResolutionTierLow
                : UniversalAdditionalLightData.AdditionalLightsShadowResolutionTierMedium;
            for (int i = 0; i < fixtures.Length; i++)
            {
                var fixture = fixtures[i];
                var housing = createLantern(fixture.position);
                housing.name = fixture.id + " lantern";

                // Start the cone below the glass and in front of the bracket.
                var emitter = new GameObject(fixture.id + " light");
                emitter.transform.SetParent(housing, false);
                emitter.transform.position = fixture.position + new Vector3(0, -.19f, -.06f);
                emitter.transform.rotation = Quaternion.LookRotation(fixture.direction);
                var light = emitter.AddComponent<Light>();
                light.enabled = false;
                light.type = LightType.Spot;
                light.color = new Color(1f, .76f, .51f);
                light.range = fixture.range;
                light.spotAngle = fixture.cone;
                light.innerSpotAngle = fixture.innerCone;
                light.shadows = LightShadows.Soft;
                light.shadowBias = .10f;
                light.shadowNormalBias = .25f;
                light.shadowNearPlane = .09f;
                light.GetUniversalAdditionalLightData().additionalLightsShadowResolutionTier = shadowTier;
                lights[i] = (light, fixture.intensity);
            }

            Mode = HarborPracticalMode.Off;
        }

        // Portable lights share the day/night switch. The fixed porch and market
        // fixtures keep the shadow maps while the smaller lamps light their own patch.
        internal Light AddGardenLamp(Transform parent, GardenFurniture.Lamp definition)
        {
            if (definition == null || definition.range <= 0) return null;
            var node = new GameObject("Garden lamp glow");
            node.transform.SetParent(parent, false);
            node.transform.localPosition = Vector3.up * definition.height;
            var light = node.AddComponent<Light>();
            light.type = LightType.Point;
            light.color = new Color(1f, .75f, .46f);
            light.shadows = LightShadows.None;
            light.range = definition.range;
            gardenLamps.Add(light, definition.intensity);
            ApplyStrength(light, definition.intensity, Strength);
            return light;
        }

        internal void RemoveGardenLamp(Light light)
        {
            if (!light) return;
            gardenLamps.Remove(light);
            light.enabled = false;
        }

        float Strength => mode == HarborPracticalMode.Off ? 0 : Mathf.SmoothStep(0, 1, night);

        internal void SetNight(float amount)
        {
            night = amount;
            float strength = Strength;
            foreach (var entry in lights) ApplyStrength(entry.light, entry.intensity, strength);
            foreach (var (light, intensity) in gardenLamps) ApplyStrength(light, intensity, strength);
        }

        static void ApplyStrength(Light light, float intensity, float strength)
        {
            light.enabled = strength > .01f;
            light.intensity = intensity * strength;
        }

    }
}
