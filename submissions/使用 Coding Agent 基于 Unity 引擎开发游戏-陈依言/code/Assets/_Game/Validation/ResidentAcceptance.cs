using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckResident()
        {
            Need(Screen.width == 1600 && Screen.height == 900, "use the standard player resolution");
            var actor = game.World.Residents[0];
            var profile = actor.Profile;
            var gift = game.State.Item(profile.giftId);
            var reward = profile.rewardId;
            if (HarborGame.Flag("-harbor-resident-resume"))
            {
                var memory = game.State.ResidentHistory(profile);
                Need(game.State.day == 29 && actor.Node == profile.rain.node &&
                    memory != null && memory.visits == 2 && memory.lastGift == 28 && memory.rewardReceived &&
                    gift.produce == 1 && game.State.CountGarden(reward, false) == 1,
                    "cold launch restores the relationship, gift and rain schedule");
                Debug.Log("SPROUT_RESIDENT_COLD_RESTART visits=2 giftDay=28 lantern=1 shelter=true");
                yield break;
            }
            Need(game.State.day == 28 && !game.State.IsRainy && gift.produce == 2 &&
                actor.Node == profile.dry[0].node, "use the resident fixture");

            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            game.SelectTool(GardenTool.Pick);
            var from = profile.route[2];
            var next = profile.route[3];
            Vector3 direction = (next - from).normalized;
            var blocker = new GameObject("Resident route test obstruction", typeof(BoxCollider));
            blocker.transform.SetPositionAndRotation(Vector3.Lerp(from, next, .58f) + Vector3.up * .52f,
                Quaternion.LookRotation(direction));
            blocker.GetComponent<BoxCollider>().size = new Vector3(1.14f, 1.04f, .14f);
            Physics.SyncTransforms();

            game.State.minutesSinceDawn = profile.dry[1].minute - FarmClock.Dawn + 1;
            yield return new WaitForSecondsRealtime(1.03f);
            float blockedTravel = Vector3.Dot(actor.Position - from, direction);
            Need(actor.Node == 2 && blockedTravel > .06f && blockedTravel < .44f && actor.Speed < .20f,
                "resident accelerates and stalls at a collider without passing through it");
            blocker.SetActive(false);
            Destroy(blocker);
            Physics.SyncTransforms();
            double deadline = Time.realtimeSinceStartupAsDouble + 6;
            while (actor.Node != 4 && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            Need(actor.Node == 4 && Vector2.Distance(new Vector2(actor.Position.x, actor.Position.z),
                new Vector2(profile.route[4].x, profile.route[4].z)) < .105f, "the dry schedule resumed to the bank");

            FaceResident(actor);
            Need(!game.State.CanGiftResident(profile) && game.Interact() && game.Hud.Panel == ScreenPanel.Resident,
                "E greets a nearby resident in the field");
            Need(game.ResidentLine == profile.firstLine && game.State.ResidentHistory(profile).visits == 1 &&
                game.State.CountGarden(reward) == 0, "first introduction creates one visit");
            var holding = actor.Position;
            game.State.minutesSinceDawn = profile.dry[2].minute - FarmClock.Dawn + 1;
            yield return new WaitForSecondsRealtime(.22f);
            Need(Vector2.Distance(new Vector2(holding.x, holding.z), new Vector2(actor.Position.x, actor.Position.z)) < .007f,
                "resident pauses their schedule during the conversation");
            game.State.minutesSinceDawn = profile.dry[1].minute - FarmClock.Dawn + 1;

            yield return ClickVisible("送蜜橘");
            Need(gift.produce == 1 && game.State.ResidentHistory(profile).lastGift == 28 &&
                game.ResidentLine == profile.giftLine && !NamedButton("送蜜橘"), "clicking gives one fruit and updates the response");
            game.Hud.Close();
            game.Reload();
            FaceResident(actor);
            Need(game.Interact() && game.State.ResidentHistory(profile).visits == 1 &&
                !NamedButton("送蜜橘") && !NamedButton("收下庭院灯"), "repeated conversations and reload keep the daily visit and gift limits");
            game.Hud.Close();
            actor.MotorRoot.rotation = Quaternion.LookRotation(new Vector3(.72f, 0, -1));
            yield return PropDetailPicture("Liqiao-Bank", actor.Position, .72f, 1.25f, offscreen: true);

            game.Warp(game.World.Door + Vector3.back * .93f);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "use the actual farmhouse door");
            yield return ClickVisible("休息到明天");
            deadline = Time.realtimeSinceStartupAsDouble + 6;
            while ((game.Resting || game.State.day == 28) && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            Need(game.State.day == 29 && game.State.IsRainy && actor.Node == profile.rain.node &&
                game.World.RainVisible, "the resident is under the north bank shelter on a rainy morning");

            FaceResident(actor);
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Resident &&
                game.ResidentLine == profile.rain.line && game.State.ResidentHistory(profile).visits == 2,
                "second morning gives the rainy dialogue and second visit");
            yield return ClickVisible("收下庭院灯");
            Need(game.State.CountGarden(reward, false) == 1 && game.State.Item(profile.giftId).produce == 1 &&
                game.State.ResidentHistory(profile).rewardReceived && !NamedButton("收下庭院灯"),
                "the one-time thank-you joins the regular furniture inventory");
            game.Hud.Close();
            actor.MotorRoot.rotation = Quaternion.LookRotation(new Vector3(.72f, 0, -1));
            yield return PropDetailPicture("Liqiao-Shelter", actor.Position, .89f, 1.38f, offscreen: true);
            game.Reload();
            Need(game.State.CountGarden(reward) == 1 && !game.State.CanReceiveResidentGift(profile),
                "saving keeps the reward redeemed");
            MeasureResidentMove(profile.walkingSpeed);
            string mode = HarborGame.Arg("-harbor-resident-move") == "vibe" ? "vibe" : "spec";
            Debug.Log($"SPROUT_RESIDENT_ROUTE mode={mode} collision=true resume=true bank=true pause=true rain=true gift=true save=true");
        }

        void FaceResident(ResidentActor actor)
        {
            game.Warp(actor.Position + Vector3.back * .90f);
            game.Player.rotation = Quaternion.LookRotation(Vector3.forward);
        }

        delegate Vector3 ResidentStep(Vector3 velocity, Vector3 offset, float dt, float cap);

        static (float time, float entry, float topSpeed) Arrival(ResidentStep step, float speed)
        {
            const float dt = 1f / 60;
            const float distance = 2.42f;
            Vector3 target = Vector3.right * distance;
            Vector3 position = default, velocity = default;
            float top = 0;
            for (int i = 1; i <= 360; i++)
            {
                velocity = step(velocity, target - position, dt, speed);
                position += velocity * dt;
                top = Mathf.Max(top, velocity.magnitude);
                Need(position.x <= distance + .002f && velocity.y == 0, "arrival respects the planar target");
                if (Vector3.Distance(target, position) <= .066f)
                    return (i * dt, velocity.magnitude, top);
            }
            throw new InvalidOperationException("Did not reach the shared waypoint radius");
        }

        static void MeasureResidentMove(float speed)
        {
            var vibe = Arrival(ResidentMoveVibe.Step, speed);
            var spec = Arrival(ResidentMoveSpec.Step, speed);
            Need(vibe.topSpeed <= speed + .001f && spec.topSpeed <= speed + .001f, "both steering versions cap speed");
            Debug.Log(FormattableString.Invariant(
                $"SPROUT_RESIDENT_MOVE distance=2.42 radius=.066 vibeTime={vibe.time:F3} specTime={spec.time:F3} vibeEntry={vibe.entry:F3} specEntry={spec.entry:F3} vibePeak={vibe.topSpeed:F3} specPeak={spec.topSpeed:F3}"));
        }
    }
}
