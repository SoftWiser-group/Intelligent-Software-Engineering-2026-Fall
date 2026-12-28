using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const string AmbientOcclusionPreference = "harbor.ambient-occlusion";
        ScreenSpaceAmbientOcclusion ambientOcclusion;
        bool ambientOcclusionWasActive;

        internal bool HasAmbientOcclusion => ambientOcclusion;
        internal bool AmbientOcclusionEnabled => ambientOcclusion && ambientOcclusion.isActive;

        void InitializeAmbientOcclusion()
        {
            if (GraphicsSettings.currentRenderPipeline is not UniversalRenderPipelineAsset pipeline) return;

            foreach (var renderer in pipeline.rendererDataList)
            {
                if (!renderer) continue;
                foreach (var feature in renderer.rendererFeatures)
                {
                    if (feature is not ScreenSpaceAmbientOcclusion occlusion) continue;
                    ambientOcclusion = occlusion;
                    ambientOcclusionWasActive = occlusion.isActive;
                    return;
                }
            }
        }

        void ConfigureAmbientOcclusion()
        {
            if (!ambientOcclusion) return;
            SetAmbientOcclusion(Arg("-harbor-ssao") switch
            {
                "off" => false,
                "on" => true,
                _ => ambientOcclusionWasActive && (isolatedRun || PlayerPrefs.GetInt(AmbientOcclusionPreference, 1) != 0)
            });
        }

        internal void SetAmbientOcclusion(bool enabled)
        {
            if (ambientOcclusion) ambientOcclusion.SetActive(enabled);
        }

        internal void ToggleAmbientOcclusion()
        {
            SetAmbientOcclusion(!AmbientOcclusionEnabled);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(AmbientOcclusionPreference, AmbientOcclusionEnabled ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
