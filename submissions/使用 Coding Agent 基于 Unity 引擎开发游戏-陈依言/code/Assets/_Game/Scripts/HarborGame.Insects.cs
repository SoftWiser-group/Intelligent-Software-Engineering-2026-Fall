using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        const float NetDuration = .48f;
        const float NetContact = .59f;
        InsectActor netTarget;
        Vector3 netAim;
        float netTime;

        internal bool CatchingInsect => netTarget != null;

        internal bool TryNetInsect()
        {
            if (Resting || Working || Placing || ChargingWater || InsideCottage ||
                Hud.Panel != ScreenPanel.None || fishing != null) return false;
            var actor = World.Insects.Aim(State, Player.position, Player.forward);
            if (actor == null) return false;

            netTarget = actor;
            netAim = actor.Position;
            netTime = 0;
            Player.rotation = Quaternion.LookRotation(Flat(netAim - Player.position));
            rig.ResetGait();
            return true;
        }

        void TickInsectNet(float dt)
        {
            float previous = netTime / NetDuration;
            netTime = Mathf.Min(NetDuration, netTime + dt);
            float progress = netTime / NetDuration;
            rig.Tick(GardenTool.Pick, 0, progress, dt);
            if (previous < NetContact && progress >= NetContact)
            {
                var rim = rig.PoseInsectNet(netAim, NetContact);
                World.Sound.Play(HarborCue.NetSwish);
                if (World.Insects.Observe(State, netTarget, rim, Player.position))
                {
                    var species = netTarget.Site.Species;
                    World.Sound.Play(HarborCue.InsectSeen);
                    Hud.Toast(species.label + (State.InsectsSeen(species.id) == 1 ? "记入图鉴" : "观察完成"));
                    Save();
                }
                else
                {
                    netTarget.Startle(Player.position);
                    Hud.Toast("飞走了");
                }
            }
            rig.PoseInsectNet(netAim, progress);
            if (progress >= 1f) CancelInsectNet();
        }

        void CancelInsectNet()
        {
            if (!CatchingInsect) return;
            netTarget = null;
            rig.HideInsectNet();
        }
    }

    internal sealed partial class FarmerRig
    {
        Transform insectNet;

        internal Vector3 PoseInsectNet(Vector3 aim, float unit)
        {
            insectNet ??= world.Model("InsectNet", Vector3.zero, parent: grip);
            insectNet.gameObject.SetActive(true);
            float lift = Mathf.SmoothStep(0f, 1f, unit / .26f);
            float strike = Mathf.SmoothStep(0f, 1f, (unit - .27f) / .32f);
            float finish = Mathf.SmoothStep(0f, 1f, (unit - .64f) / .36f);
            Vector3 hand = root.TransformPoint(new Vector3(
                .34f - .25f * strike + .17f * finish,
                .94f + .4f * (lift - strike) - .22f * finish,
                .08f + .29f * strike - .30f * finish));
            AimPalm(rightArm.node, grip.position, hand);
            leftArm.Angle(-12f - 24f * (lift - strike) + 15f * finish);
            var towards = aim - grip.position;
            if (towards.sqrMagnitude < .01f) towards = root.forward;
            insectNet.rotation = Quaternion.AngleAxis(63f * (lift - strike) - 46f * finish, root.up) *
                Quaternion.AngleAxis(-41f * (lift - strike) + 27f * finish, root.right) *
                Quaternion.LookRotation(towards);
            return insectNet.TransformPoint(0, 0, .78f);
        }

        internal void HideInsectNet()
        {
            if (insectNet) insectNet.gameObject.SetActive(false);
        }
    }
}
