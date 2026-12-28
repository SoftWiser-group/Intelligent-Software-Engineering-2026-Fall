using UnityEngine.EventSystems;

namespace SproutHarbor
{
    // In -harbor-check the pointer is supplied by the test, including when the desktop focus changes.
    public sealed class HarborValidationEventSystem : EventSystem
    {
        protected override void OnApplicationFocus(bool hasFocus) => base.OnApplicationFocus(true);
    }
}
