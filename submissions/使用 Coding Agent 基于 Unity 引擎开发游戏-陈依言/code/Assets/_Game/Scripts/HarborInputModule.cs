using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed class HarborInputModule : StandaloneInputModule
    {
        internal void ReleaseVirtualInput(BaseInput restore)
        {
            foreach(var pointer in m_PointerData.Values)
            {
                // Release the pressed visual and any drag without dispatching a click.
                pointer.eligibleForClick=false;
                ExecuteEvents.Execute(pointer.pointerPress,pointer,ExecuteEvents.pointerUpHandler);
                if(pointer.dragging)ExecuteEvents.Execute(pointer.pointerDrag,pointer,ExecuteEvents.endDragHandler);
            }
            DeactivateModule();
            inputOverride=restore;
        }
    }
}
