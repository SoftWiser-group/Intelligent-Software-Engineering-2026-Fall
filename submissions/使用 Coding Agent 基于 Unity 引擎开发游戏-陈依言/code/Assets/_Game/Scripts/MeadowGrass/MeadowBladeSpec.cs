using UnityEngine;

namespace SproutHarbor
{
    internal static class MeadowBladeSpec
    {
        internal static Vector4 Sample(float t, float height, float halfWidth, float lean, float curl)
        {
            t = Mathf.Clamp01(t);
            float u = 1f - t;
            var first = new Vector3(0f, .42f * height, .04f * lean);
            var second = new Vector3(.21f * curl, .96f * height, .49f * lean);
            var tip = new Vector3(curl, .90f * height, lean);
            Vector3 center = 3f * u * u * t * first + 3f * u * t * t * second + t * t * t * tip;
            float width = t <= .3f
                ? Mathf.SmoothStep(.60f, 1f, t / .3f)
                : Mathf.SmoothStep(1f, 0f, (t - .3f) / .7f);
            return new Vector4(center.x, center.y, center.z, halfWidth * width);
        }
    }
}
