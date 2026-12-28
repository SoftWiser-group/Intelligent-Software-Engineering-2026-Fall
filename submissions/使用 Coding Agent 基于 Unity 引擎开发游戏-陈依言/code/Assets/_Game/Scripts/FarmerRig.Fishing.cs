using UnityEngine;

namespace SproutHarbor
{
    internal sealed partial class FarmerRig
    {
        Transform rod;
        static readonly Vector3 LineEye = new(0, .189f, 1.32f);
        internal Vector3 FishingTip => rod.TransformPoint(LineEye);

        void ShowRod(bool equipped)
        {
            if (equipped && !rod) rod = world.Model("FishingRod", Vector3.zero, 1, 0, grip);
            if (rod && rod.gameObject.activeSelf != equipped) rod.gameObject.SetActive(equipped);
        }

        void CarryRod()
        {
            rightArm.Angle(-19f);
            grip.rotation = root.rotation * Quaternion.Euler(-26f, -11f, 14f);
        }

        internal void PoseFishing(FishingCast cast)
        {
            ShowRod(true);
            float pitch = -19f, reach = -32f, support = -25f;
            if (cast.Phase == FishingPhase.Casting)
            {
                float progress = cast.CastProgress;
                float cock = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0, .33f, progress));
                float sweep = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(.33f, .76f, progress));
                pitch = Mathf.Lerp(-26f, -106f, cock) + 94f * sweep;
                reach = -28f - 74f * cock + 58f * sweep;
                support = -16f - 22f * cock + 9f * sweep;
            }
            else if (cast.Phase == FishingPhase.Bite)
            {
                pitch = -10f;
                reach = -42f;
                support = -29f;
            }
            else if (cast.Phase == FishingPhase.Reeling)
            {
                float lift = Mathf.SmoothStep(0, 1, Mathf.InverseLerp(0, .50f, cast.ReelProgress));
                pitch -= 35f * lift;
                reach -= 34f * lift;
                support -= 18f * lift;
            }

            head.Angle(8f);
            rightArm.Angle(reach);
            leftArm.Angle(support);
            grip.rotation = root.rotation * Quaternion.Euler(pitch, -6f, 4f);
        }
    }
}
