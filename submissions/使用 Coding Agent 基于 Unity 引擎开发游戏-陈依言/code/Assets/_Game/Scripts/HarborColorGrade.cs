using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    [Serializable]
    public sealed class HarborGradeSettings
    {
        // RGB trackball values as used by the URP Volume inspector.
        public Vector3 shadows, midtones, highlights;
        public float strength, rainWeight, nightWeight;
    }

    internal sealed class HarborColorGrade : MonoBehaviour
    {
        UniversalAdditionalCameraData cameraData;
        HarborNightGlow nightGlow;
        Volume volume;
        VolumeProfile profile;
        ShadowsMidtonesHighlights tones;
        HarborGradeSettings settings;
        bool originalPostProcessing;
        bool gradeEnabled = true;

        internal void Initialize(Camera camera)
        {
            cameraData = camera.GetUniversalAdditionalCameraData();
            nightGlow = HarborNightGlow.For(camera);
            originalPostProcessing = cameraData.renderPostProcessing;
            profile = ScriptableObject.CreateInstance<VolumeProfile>();
            tones = profile.Add<ShadowsMidtonesHighlights>();
            tones.shadowsStart.Override(.03f);
            tones.shadowsEnd.Override(.42f);
            tones.highlightsStart.Override(.44f);
            tones.highlightsEnd.Override(.87f);
            volume = gameObject.AddComponent<Volume>();
            volume.isGlobal = true;
            volume.priority = 1f;
            volume.sharedProfile = profile;
        }

        bool HasGrade => settings != null && settings.strength > 0f;

        internal void Apply(HarborGradeSettings selected)
        {
            settings = selected;
            if (HasGrade)
            {
                tones.shadows.Override(settings.shadows);
                tones.midtones.Override(settings.midtones);
                tones.highlights.Override(settings.highlights);
            }
            Refresh();
        }

        internal void SetWeather(bool raining, float night)
        {
            if (!HasGrade) return;
            var dayWeight = raining ? settings.rainWeight : 1f;
            volume.weight = Mathf.Clamp01(settings.strength * Mathf.Lerp(dayWeight, settings.nightWeight, night));
        }

        internal void SetEnabled(bool enabled)
        {
            gradeEnabled = enabled;
            Refresh();
        }

        void Refresh()
        {
            volume.enabled = HasGrade && gradeEnabled;
            SyncCamera();
        }

        internal void SyncCamera()
        {
            cameraData.renderPostProcessing = originalPostProcessing || volume.enabled || (nightGlow && nightGlow.BloomActive)
                || cameraData.antialiasing != AntialiasingMode.None;
        }

        void OnDestroy()
        {
            Destroy(tones);
            Destroy(profile);
        }
    }
}
