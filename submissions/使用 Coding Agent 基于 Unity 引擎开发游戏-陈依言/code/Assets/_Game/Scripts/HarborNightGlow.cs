using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal enum HarborGlowMode { Off, Vibe, Spec }

    internal sealed class HarborNightGlow : MonoBehaviour
    {
        internal readonly struct Source
        {
            internal readonly Renderer Renderer;
            internal readonly Material Material;
            internal readonly int Submesh;

            internal Source(Renderer renderer, Material material, int submesh)
            {
                Renderer = renderer;
                Material = material;
                Submesh = submesh;
            }
        }

        static readonly int WindowGlow = Shader.PropertyToID("_HarborWindowGlow");
        static readonly int LampGlow = Shader.PropertyToID("_HarborLampGlow");
        static readonly int FinishPalette = Shader.PropertyToID("_HarborFinishPalette");
        static readonly int CullMode = Shader.PropertyToID("_Cull");
        readonly List<Source> sources = new();
        readonly Dictionary<Material, Material> sourceMaterials = new();
        Shader sourceShader;
        HarborGlowVibe bloom;
        bool raining;
        float night;

        internal HarborGlowMode Mode { get; private set; }
        internal IReadOnlyList<Source> Sources => sources;
        internal float SelectiveStrength { get; private set; }
        internal bool BloomActive => bloom?.Active == true;
        internal bool EmissionActive => night > .001f;

        internal static HarborNightGlow For(Camera camera) =>
            camera && camera.TryGetComponent<HarborNightGlow>(out var glow) ? glow : null;

        internal void Register(Transform model)
        {
            foreach (var renderer in model.GetComponentsInChildren<MeshRenderer>(true))
            {
                var materials = renderer.sharedMaterials;
                for (int i = 0; i < materials.Length; i++)
                {
                    var material = materials[i];
                    if (!material || !material.HasProperty(WindowGlow) ||
                        material.GetFloat(WindowGlow) + material.GetFloat(LampGlow) <= 0f) continue;
                    if (!sourceMaterials.TryGetValue(material, out var emission))
                    {
                        if (!sourceShader) sourceShader = Resources.Load<Shader>("HarborArt/GlowSource");
                        if (!sourceShader) return;
                        emission = CoreUtils.CreateEngineMaterial(sourceShader);
                        emission.SetVectorArray(FinishPalette, material.GetVectorArray(FinishPalette));
                        emission.SetFloat(WindowGlow, material.GetFloat(WindowGlow));
                        emission.SetFloat(LampGlow, material.GetFloat(LampGlow));
                        emission.SetFloat(CullMode, material.GetFloat(CullMode));
                        sourceMaterials.Add(material, emission);
                    }
                    sources.Add(new Source(renderer, emission, i));
                }
            }
        }

        internal void Unregister(Transform model) =>
            sources.RemoveAll(source => !source.Renderer || source.Renderer.transform.IsChildOf(model));

        internal void Select(HarborGlowMode mode)
        {
            if (mode == Mode) return;
            Mode = mode;
            Apply();
        }

        internal void SetNight(float amount, bool rain)
        {
            night = amount;
            raining = rain;
            Apply();
        }

        void Apply()
        {
            float fade = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.12f, .90f, night));
            SelectiveStrength = Mode == HarborGlowMode.Spec ? fade * (raining ? .28f : .24f) : 0f;
            if (Mode == HarborGlowMode.Vibe) bloom ??= new HarborGlowVibe(GetComponent<Camera>());
            if (bloom == null) return;

            bool wasActive = bloom.Active;
            bloom.Apply(Mode == HarborGlowMode.Vibe ? night : 0f, raining);
            if (bloom.Active != wasActive) HarborSceneLooks.SyncCameraPostProcessing();
        }

        void OnDestroy()
        {
            bloom?.Dispose();
            foreach (var emission in sourceMaterials.Values) CoreUtils.Destroy(emission);
        }
    }
}
