using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    // The virtual pointer supplies clicks to the normal uGUI input module during playback.
    public sealed class HarborStudyPointer : BaseInput
    {
        public Vector2 position;
        int down = -10, up = -9, wheelAt = -10;
        float wheelAmount;
        internal bool AllowEscTakeover { get; set; }
        bool Interrupted => AllowEscTakeover && Input.GetKeyDown(KeyCode.Escape);
        public override int touchCount => 0;
        public override float GetAxisRaw(string axisName) => 0f;
        public override bool GetButtonDown(string buttonName) => false;
        public override bool mousePresent => true;
        public override Vector2 mousePosition => position;
        public override Vector2 mouseScrollDelta => !Interrupted && Time.frameCount==wheelAt ? new Vector2(0,wheelAmount) : Vector2.zero;
        public override bool GetMouseButtonDown(int button) => !Interrupted && button==0 && Time.frameCount==down;
        public override bool GetMouseButtonUp(int button) => !Interrupted && button==0 && Time.frameCount==up;
        public override bool GetMouseButton(int button) => !Interrupted && button==0 && Time.frameCount>=down && Time.frameCount<up;
        public void Click(){ down=Time.frameCount+1; up=down+1; }
        public void Hold(){ down=Time.frameCount+1; up=int.MaxValue; }
        public void Release(){ up=Time.frameCount+1; }
        public void Wheel(float delta){ wheelAmount=delta; wheelAt=Time.frameCount+1; }
    }
}
