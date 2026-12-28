using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal sealed class HarborGlowVibe : IDisposable
    {
        readonly Volume volume;
        readonly VolumeProfile profile;
        readonly Bloom bloom;
        readonly float clearIntensity;

        internal HarborGlowVibe(Camera camera)
        {
            var settings = Resources.Load<VolumeProfile>("HarborNightBloom");
            if (!settings || !settings.TryGet<Bloom>(out var template))
                throw new InvalidOperationException("Missing HarborNightBloom volume profile");

            // Keep the exact Bloom variant used at runtime in URP's build analysis.
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            bloom = UnityEngine.Object.Instantiate(template);
            profile.components.Add(bloom);
            clearIntensity = bloom.intensity.value;

            var holder = new GameObject("Harbor Night Bloom");
            holder.SetActive(false);
            holder.layer = camera.gameObject.layer;
            holder.transform.SetParent(camera.transform, false);
            volume = holder.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 2f;
            volume.sharedProfile = profile;
        }

        internal bool Active => volume && volume.isActiveAndEnabled;

        internal void Apply(float night, bool raining)
        {
            if (!volume) return;

            float fade = Mathf.SmoothStep(0f, 1f, Mathf.InverseLerp(.12f, .9f, night));
            bloom.intensity.Override(fade * (clearIntensity + (raining ? .08f : 0f)));
            bool shouldRender = fade > 0f;
            if (volume.gameObject.activeSelf != shouldRender)
                volume.gameObject.SetActive(shouldRender);
        }

        public void Dispose()
        {
            if (volume)
            {
                volume.gameObject.SetActive(false);
                UnityEngine.Object.Destroy(volume.gameObject);
            }
            UnityEngine.Object.Destroy(bloom);
            UnityEngine.Object.Destroy(profile);
        }
    }
}
