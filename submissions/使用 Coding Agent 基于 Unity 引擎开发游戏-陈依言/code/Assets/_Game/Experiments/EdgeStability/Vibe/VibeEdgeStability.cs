using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal static class VibeEdgeStability
    {
        internal static void Apply(Camera camera, UniversalAdditionalCameraData data)
        {
            if (camera == null || data == null) return;

            // SMAA reduces stair stepping on thin, high-contrast edges while keeping
            // the source resolution and painted textures crisp during camera motion.
            data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.High;
        }
    }
}
