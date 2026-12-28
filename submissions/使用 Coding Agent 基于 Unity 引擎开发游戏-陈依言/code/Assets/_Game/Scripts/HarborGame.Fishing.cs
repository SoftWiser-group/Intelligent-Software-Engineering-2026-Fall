using System;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborGame
    {
        FishingCast fishing;
        HarborFishingView fishingView;
        int castNumber;

        internal FishingMode FishingMethod { get; set; } = FishingMode.Spec;
        internal FishingCast ActiveCast => fishing;
        internal HarborFishingView FishingView => fishingView;

        Vector3? FishingCameraTarget =>
            Tool == GardenTool.Fish && (Hud == null || Hud.Panel == ScreenPanel.None)
                ? (fishing?.Spot ?? FishingCatalog.Current.Near(Player.position))?.FloatPoint(World.Bank.WaterHeight)
                : null;

        void ConfigureFishing()
        {
            if (string.Equals(Arg("-harbor-fishing"), "vibe", StringComparison.OrdinalIgnoreCase))
                FishingMethod = FishingMode.Vibe;
            foreach (var spot in FishingCatalog.Current.spots)
            {
                Vector3 direction = Flat(spot.FloatPoint(World.Bank.WaterHeight) - spot.StandingPoint).normalized;
                World.Model("FishingRest", spot.StandingPoint + direction * .47f, .91f,
                    Quaternion.LookRotation(direction).eulerAngles.y);
            }
        }

        bool ReelIn()
        {
            if (fishing.Phase == FishingPhase.Reeling) return true;
            if (fishing.Phase == FishingPhase.Casting) return true;
            if (fishing.Phase != FishingPhase.Bite || fishing.Overdue)
            {
                Hud.Toast(fishing.Overdue ? "鱼游走了" : "收线早了");
                CancelFishing();
                return true;
            }
            if (!State.LandFish(fishing.Fish))
            {
                CancelFishing();
                Hud.Toast("竹篮装满了");
                return true;
            }

            fishing.StartReel();
            World.Sound.Play(HarborCue.FishLanded);
            Hud.Harvested(fishing.Fish, 1);
            Save();
            return true;
        }

        bool TryFishing()
        {
            if (fishing != null) return ReelIn();
            var spot = FishingCatalog.Current.Near(Player.position);
            if (spot == null) return false;
            if (State.RiverResting) { Hud.Toast("明早再来钓鱼"); return true; }

            int seed = unchecked(State.day * 73856093 ^ spot.ordinal * 19349663 ^ ++castNumber * 83492791);
            var fish = spot.Choose(State, seed ^ 0x067F1CB9);
            if (fish == null) { Hud.Toast("竹篮装满了"); return true; }

            Hud.ClearToast();
            bool rain = State.IsRainy;
            var cadence = FishingMethod == FishingMode.Spec
                ? SpecFishingCadence.Create(seed, rain, fish.difficulty)
                : VibeFishingCadence.Create(seed, rain, fish.difficulty);
            fishingView ??= new HarborFishingView(World, transform);
            fishing = new FishingCast(spot, fish, cadence, State.day);
            Player.rotation = Quaternion.LookRotation(Flat(spot.FloatPoint(World.Bank.WaterHeight) - Player.position));
            return true;
        }

        internal void TickFishing(float dt)
        {
            if (fishing == null) return;
            if (fishing.Day != State.day || Tool != GardenTool.Fish ||
                FishingCatalog.Current.Near(Player.position) != fishing.Spot)
            {
                CancelFishing();
                return;
            }
            var previous = fishing.Phase;
            fishing.Advance(dt);
            if (fishing.Overdue)
            {
                CancelFishing();
                Hud.Toast("鱼游走了");
            }
            else if (fishing.Completed) CancelFishing();
            else
            {
                var phase = fishing.Phase;
                if (previous == FishingPhase.Casting && phase != FishingPhase.Casting)
                    World.Sound.Play(HarborCue.FloatSplash);
                if (previous != FishingPhase.Bite && phase == FishingPhase.Bite)
                    World.Sound.Play(HarborCue.FishBite);

                rig.PoseFishing(fishing);
                fishingView.Draw(fishing, rig.FishingTip, rig.HandoffPoint, Player.forward);
            }
        }

        string FishingHint()
        {
            if (fishing != null)
                return fishing.Phase switch
                {
                    FishingPhase.Waiting => "等浮漂下沉",
                    FishingPhase.Bite => "E  收线",
                    _ => string.Empty
                };
            return State.RiverResting ? "明早再来钓鱼" : "E  抛竿";
        }

        void CancelFishing()
        {
            if (fishing == null) return;
            fishing = null;
            fishingView.Hide();
        }
    }
}
