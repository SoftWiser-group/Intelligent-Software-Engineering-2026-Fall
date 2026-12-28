using System;
using System.Collections;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckHenLife()
        {
            const float dt = 1f / 120f;
            var yard = game.World.ChickenYard;
            var hen = yard.Routine;
            var farm = game.State;
            var view = game.World.View;
            bool vibe = HarborGame.Arg("-harbor-hen-gait") == "vibe";
            var player = yard.Access + new Vector3(.12f, 0f, .49f);
            int roost = RanchCatalog.Current.roostMinute - FarmClock.Dawn;
            bool savedEnabled = game.enabled;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            bool savedCanvas = canvas.enabled;
            game.enabled = false;
            canvas.enabled = false;
            try
            {
                farm.day = 30;
                farm.minutesSinceDawn = 0f;
                game.World.Refresh(farm);
                HarborSceneLooks.SetFarmTime(12.5f * 60f);
                for (int i = 0; i < 640 && !hen.AtStop; i++)
                    yard.Tick(dt, false, player);

                Need(!farm.IsRainy && farm.CareForHen(), "The motion study needs a newly released hen");
                game.World.Refresh(farm);
                var beforeFacing = hen.Facing;
                var beforeLeft = yard.LeftFootPosition;
                var beforeRight = yard.RightFootPosition;
                float beforeDistance = hen.Walked, beforeTravel = 0f;
                var beforeLeftPose = Gait(vibe, beforeDistance, false);
                var beforeRightPose = Gait(vibe, beforeDistance, true);
                double footTravel = 0, bodyTravel = 0;
                float peakSlide = 0f, bestAttention = 0f, grassGap = float.PositiveInfinity;
                int samples = 0, visits = 0, lastVisit = -1;
                bool swing = false, forage = false;
                for (int tick = 0; tick < 12 * 120; tick++)
                {
                    yard.Tick(dt, false, player);
                    var left = Gait(vibe, hen.Walked, false);
                    var right = Gait(vibe, hen.Walked, true);
                    bool straight = hen.Travel >= .005f && beforeTravel >= .005f
                        && Vector3.Dot(beforeFacing, hen.Facing) > .999995f;
                    if (straight)
                    {
                        SamplePlant(beforeLeft, yard.LeftFootPosition, beforeLeftPose, left, hen.Travel);
                        SamplePlant(beforeRight, yard.RightFootPosition, beforeRightPose, right, hen.Travel);
                    }
                    beforeLeft = yard.LeftFootPosition;
                    beforeRight = yard.RightFootPosition;
                    beforeLeftPose = left;
                    beforeRightPose = right;
                    beforeFacing = hen.Facing;
                    beforeTravel = hen.Travel;
                    bestAttention = Mathf.Max(bestAttention, Mathf.Abs(yard.HeadAttention));
                    if (hen.AtStop && hen.ForageIndex != lastVisit)
                    {
                        lastVisit = hen.ForageIndex;
                        visits++;
                    }

                    if (!swing && hen.Travel >= .005f && hen.Position.x >= .90f && hen.Position.z >= .04f)
                    {
                        swing = true;
                        FrameHen(view, yard.HenPosition + Vector3.up * .37f, 1.13f);
                        yield return Picture("Hen-Stride");
                    }
                    if (!forage && hen.AtStop && hen.Position.z > .04f && hen.Peck(fed: true) > .984f)
                    {
                        forage = true;
                        grassGap = yard.PeckGap;
                        FrameHen(view, yard.HenPosition + Vector3.up * .30f, 1.18f, new Vector3(1f, .78f, -.44f));
                        yield return Picture("Hen-Foraging");
                    }
                }
                Need(visits >= 3 && swing && forage && bestAttention >= 18f && samples >= 25,
                    $"Pasture rehearsal missed steps, feeding or player attention: visits={visits}, swing={swing}, forage={forage}, look={bestAttention}, samples={samples}");
                Need(grassGap < .045f, $"The beak missed the grass by {grassGap:F3} m");
                float ratio = (float)(footTravel / bodyTravel);
                Need(vibe || ratio < .075f, $"The constrained stance slid {ratio:P1} of the body's ground travel");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_HEN_GAIT mode={(vibe ? "vibe" : "spec")} pairs={samples} footM={footTravel:F5} bodyM={bodyTravel:F5} ratio={ratio:F4} peakMm={peakSlide*1000f:F2} visits={visits} lookDeg={bestAttention:F1}"));

                farm.minutesSinceDawn = roost - .1f;
                Need(!farm.HenShouldRoost, "The hen was sent to the coop before the scheduled time");
                farm.minutesSinceDawn = roost;
                Need(farm.HenShouldRoost, "The hen ignored roost time");
                bool passedRamp = false;
                for (int i = 0; i < 1320 && !hen.Roosted; i++)
                {
                    yard.Tick(dt, farm.HenShouldRoost, player);
                    if (passedRamp || hen.Position.y < .22f || hen.Position.y > .30f) continue;
                    passedRamp = true;
                    Need(Mathf.Abs(hen.Position.x + .73f) < .01f, "The hen climbed outside the coop ramp");
                    HarborSceneLooks.SetFarmTime(18.5f * 60f);
                    FrameHen(view, yard.ViewCenter + new Vector3(-.48f, .08f, .12f), 1.34f);
                    yield return Picture("Hen-Ramp");
                }
                Need(passedRamp && hen.Roosted && hen.Position.z > .60f && hen.Position.y > .38f,
                    $"The hen did not enter the coop through its ramp: {hen.Place} at {hen.Position}");
                farm.minutesSinceDawn = 25 * 60 - FarmClock.Dawn;
                yard.Tick(dt, farm.HenShouldRoost, player);
                Need(hen.Roosted, "The hen woke early after midnight");

                farm.day = 29;
                farm.minutesSinceDawn = 0f;
                Need(farm.IsRainy && farm.CareForHen(), "The rainy morning was missing its feed");
                game.World.Refresh(farm);
                HarborSceneLooks.SetFarmTime(9.5f * 60f);
                bool cameDownRamp = false;
                for (int i = 0; i < 1320 && (!hen.AtStop || hen.Peck(fed: true) < .984f); i++)
                {
                    yard.Tick(dt, farm.HenShouldRoost, player);
                    cameDownRamp |= hen.Position.y > .16f && hen.Position.y < .30f;
                }
                Need(cameDownRamp && hen.Place == HenPlace.Shelter && hen.AtStop && hen.Peck(fed: true) >= .984f
                    && yard.FeedVisible, "The rainy morning did not lead through the ramp to the feed trough");
                float grainGap = yard.PeckGap;
                Need(grainGap < .045f, $"The beak missed the grain by {grainGap:F3} m");
                FrameHen(view, yard.HenPosition + new Vector3(.12f, .35f, .04f), 1.19f);
                yield return Picture("Hen-RainFeed");
                Debug.Log(FormattableString.Invariant(
                    $"SPROUT_HEN_LIFE roostMinute={RanchCatalog.Current.roostMinute} rampUp={passedRamp} rampDown={cameDownRamp} sheltered=true rainyFeed=true grassGapMm={grassGap*1000f:F1} grainGapMm={grainGap*1000f:F1} screen={Screen.width}x{Screen.height}"));

                void SamplePlant(Vector3 oldFoot, Vector3 foot, HenFootPose oldPose, HenFootPose pose, float distance)
                {
                    if (oldPose.Lift > .00001f || pose.Lift > .00001f) return;
                    float displacement = HarborHenRoutine.Flat(foot - oldFoot).magnitude;
                    samples++;
                    footTravel += displacement;
                    bodyTravel += distance;
                    peakSlide = Mathf.Max(peakSlide, displacement);
                }
            }
            finally
            {
                canvas.enabled = savedCanvas;
                game.enabled = savedEnabled;
            }
        }

        static HenFootPose Gait(bool vibe, float distance, bool right)
            => vibe ? VibeHenGait.Sample(distance, right) : SpecHenGait.Sample(distance, right);

        static void FrameHen(Camera view, Vector3 focus, float size, Vector3? from = null)
        {
            var angle = (from ?? new Vector3(.43f, .65f, -1f)).normalized;
            view.transform.SetPositionAndRotation(focus + angle * 11f, Quaternion.LookRotation(-angle));
            view.orthographicSize = size;
        }
    }
}
