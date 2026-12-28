using UnityEngine;

namespace SproutHarbor
{
    public static class HarborLighting
    {
        // Zero is painted so the scene view and a fresh player have the same default.
        static readonly int BaseLight = Shader.PropertyToID("_HarborBaseLight");
        public static bool Stylized { get; private set; } = true;

        public static void Apply(bool stylized)
        {
            Stylized = stylized;
            Shader.SetGlobalFloat(BaseLight, stylized ? 0f : 1f);
        }
    }
}
