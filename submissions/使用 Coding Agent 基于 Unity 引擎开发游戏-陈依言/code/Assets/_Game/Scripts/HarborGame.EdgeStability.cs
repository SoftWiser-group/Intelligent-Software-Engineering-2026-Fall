using System;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal enum EdgeStabilityMode { Off, Vibe, Spec }

    public sealed partial class HarborGame
    {
        const string EdgePreference = "harbor.edge-stability";
        static EdgeStabilityMode DefaultEdgeStability =>
            Application.isMobilePlatform ? EdgeStabilityMode.Spec : EdgeStabilityMode.Vibe;

        UniversalAdditionalCameraData edgeCamera;
        AntialiasingMode originalAntialiasing;
        AntialiasingQuality originalEdgeQuality;

        internal EdgeStabilityMode EdgeStability { get; private set; }

        void InitializeEdgeStability()
        {
            edgeCamera = World.View.GetUniversalAdditionalCameraData();
            originalAntialiasing = edgeCamera.antialiasing;
            originalEdgeQuality = edgeCamera.antialiasingQuality;
        }

        void ConfigureEdgeStability(bool baseline)
        {
            if (Enum.TryParse(Arg("-harbor-aa"), true, out EdgeStabilityMode requested) &&
                Enum.IsDefined(typeof(EdgeStabilityMode), requested))
            {
                SetEdgeStability(requested);
                return;
            }

            if (baseline) return;
            var saved = isolatedRun ? DefaultEdgeStability :
                (EdgeStabilityMode)PlayerPrefs.GetInt(EdgePreference, (int)DefaultEdgeStability);
            SetEdgeStability(Enum.IsDefined(typeof(EdgeStabilityMode), saved) ? saved : DefaultEdgeStability);
        }

        internal void SetEdgeStability(EdgeStabilityMode mode)
        {
            if (EdgeStability == mode) return;

            switch (mode)
            {
                case EdgeStabilityMode.Vibe:
                    VibeEdgeStability.Apply(World.View, edgeCamera);
                    break;
                case EdgeStabilityMode.Spec:
                    SpecEdgeStability.Apply(World.View, edgeCamera);
                    break;
                case EdgeStabilityMode.Off:
                    edgeCamera.antialiasing = originalAntialiasing;
                    edgeCamera.antialiasingQuality = originalEdgeQuality;
                    break;
            }

            HarborSceneLooks.SyncCameraPostProcessing();
            EdgeStability = mode;
        }

        internal void CycleEdgeStability()
        {
            var next = EdgeStability switch
            {
                EdgeStabilityMode.Off => EdgeStabilityMode.Spec,
                EdgeStabilityMode.Spec => EdgeStabilityMode.Vibe,
                _ => EdgeStabilityMode.Off
            };
            SetEdgeStability(next);
            if (!isolatedRun)
            {
                PlayerPrefs.SetInt(EdgePreference, (int)next);
                PlayerPrefs.Save();
            }
            if (Hud.Panel == ScreenPanel.SceneLooks) Hud.Open(ScreenPanel.SceneLooks);
        }
    }
}
