using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    /// <summary>
    /// Spec edge treatment: native, single-sample SMAA on the selected camera.
    /// The host owns restoring its previous camera AA settings when this mode is Off.
    /// </summary>
    internal static class SpecEdgeStability
    {
        internal static void Apply(Camera camera, UniversalAdditionalCameraData data)
        {
            if (camera == null)
                throw new System.ArgumentNullException(nameof(camera));
            if (data == null)
                throw new System.ArgumentNullException(nameof(data));

            data.antialiasing = AntialiasingMode.SubpixelMorphologicalAntiAliasing;
            data.antialiasingQuality = AntialiasingQuality.Medium;
        }
    }
}
