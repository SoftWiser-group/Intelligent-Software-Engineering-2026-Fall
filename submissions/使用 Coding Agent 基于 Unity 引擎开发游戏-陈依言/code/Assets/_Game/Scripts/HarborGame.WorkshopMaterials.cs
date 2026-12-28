using UnityEngine;

namespace SproutHarbor
{
    internal enum GroundFinishMode { Off, Vibe, Spec }
    internal enum GlazeFinishMode { Off, Vibe, Spec }

    public sealed partial class HarborGame
    {
        const string WorkshopMaterialPreference = "harbor.workshop-materials";
        static readonly int WorkshopEffects = Shader.PropertyToID("_HarborWorkshopEffects");
        static readonly int TerrainRelief = Shader.PropertyToID("_HarborTerrainRelief");
        static readonly int GlazeMode = Shader.PropertyToID("_HarborGlazeMode");
        GroundFinishMode groundFinish = GroundFinishMode.Spec;
        GlazeFinishMode glazeFinish = GlazeFinishMode.Spec;

        internal bool WorkshopMaterials { get; private set; }

        void ConfigureWorkshopMaterials(bool baseline)
        {
            groundFinish = Arg("-harbor-ground-finish") switch
            {
                "off" => GroundFinishMode.Off,
                "vibe" => GroundFinishMode.Vibe,
                _ => GroundFinishMode.Spec
            };
            glazeFinish = Arg("-harbor-glaze") switch
            {
                "off" => GlazeFinishMode.Off,
                "vibe" => GlazeFinishMode.Vibe,
                _ => GlazeFinishMode.Spec
            };
            SetWorkshopMaterials(Arg("-harbor-workshop-materials") switch
            {
                "off" => false,
                "on" => true,
                _ => !baseline && (isolatedRun || PlayerPrefs.GetInt(WorkshopMaterialPreference, 1) != 0)
            });
        }

        internal void SetWorkshopMaterials(bool enabled)
        {
            WorkshopMaterials = enabled;
            Shader.SetGlobalFloat(WorkshopEffects, enabled ? 1f : 0f);
            ApplyGroundFinish();
            ApplyGlazeFinish();
        }

        internal void SetGroundFinish(GroundFinishMode mode)
        {
            groundFinish = mode;
            ApplyGroundFinish();
        }

        void ApplyGroundFinish() =>
            Shader.SetGlobalFloat(TerrainRelief, WorkshopMaterials ? (float)groundFinish : 0f);

        internal void SetGlazeFinish(GlazeFinishMode mode)
        {
            glazeFinish = mode;
            ApplyGlazeFinish();
        }

        void ApplyGlazeFinish() =>
            Shader.SetGlobalFloat(GlazeMode, WorkshopMaterials ? (float)glazeFinish : 0f);

        internal void ToggleWorkshopMaterials()
        {
            SetWorkshopMaterials(!WorkshopMaterials);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(WorkshopMaterialPreference, WorkshopMaterials ? 1 : 0);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
