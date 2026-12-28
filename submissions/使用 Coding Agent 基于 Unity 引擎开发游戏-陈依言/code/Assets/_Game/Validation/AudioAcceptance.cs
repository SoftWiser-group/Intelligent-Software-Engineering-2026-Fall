using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckSound()
        {
            var world = game.World;
            var sound = world.Sound;
            Need(sound.EffectsEnabled && game.State.Open && !game.State.IsRainy && !world.WinterSurface.WinterClimate,
                "Start the audit in an open market on a clear spring day");
            testPointer = gameObject.AddComponent<HarborStudyPointer>();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride = testPointer;
            yield return CheckSoundscape();
            CheckFishingCues();

            var routeFrom = new Vector3(-1.29f, 0, -6.76f);
            var routeTo = new Vector3(-1.20f, 0, -4.07f);
            game.Warp(routeFrom);
            yield return WalkToRanch(routeTo);
            int grass = sound.Count(HarborCue.Grass);
            Need(grass >= 3 && sound.Count(HarborCue.Snow) == 0, "Grass sounds must follow planted steps in spring");

            yield return Work(0, GardenTool.Hoe);
            yield return Work(0, GardenTool.Water);
            Need(sound.Count(HarborCue.Hoe) == 1 && sound.Count(HarborCue.Water) == 1,
                "One hoe stroke and one watering sound should play when the actions apply");
            bool enginePlaying = sound.Playing;

            var radish = game.State.Definition("radish");
            var plot = game.State.plots[1];
            plot.tilled = true;
            plot.crop = radish.id;
            plot.nights = radish.nights;
            world.Refresh(game.State);
            yield return Work(1, GardenTool.Pick);
            Need(sound.Count(HarborCue.Harvest) == 1 && game.State.Item(radish.id).produce > 0,
                "Receiving a harvested crop should play its cue");

            int balance = game.State.coins;
            Trade();
            yield return ClickVisible($"卖出一个{radish.name}    +{radish.sell} 枚");
            Need(sound.Count(HarborCue.Coins) == 1 && game.State.coins > balance, "Selling actually triggers a coin sound");
            yield return ClickVisible("Close");

            game.Hud.Open(ScreenPanel.Controls);
            yield return ClickVisible("切换音效");
            Need(!sound.EffectsEnabled && !sound.Playing, "The mute button should stop ongoing sound effects");
            yield return ClickVisible("Close");
            game.Warp(routeFrom);
            yield return WalkToRanch(routeTo);
            Need(sound.Count(HarborCue.Grass) == grass, "Muted walking must start no additional clips");

            game.Hud.Open(ScreenPanel.Controls);
            yield return ClickVisible("切换音效");
            yield return ClickVisible("Close");
            Need(sound.EffectsEnabled, "The same switch should re-enable effects");
            game.State.day = FarmCalendar.FirstDayOfWinter + 1;
            world.Refresh(game.State);
            world.WinterSurface.Select(WinterSurfaceMode.Off);
            game.Warp(routeFrom);
            yield return WalkToRanch(routeTo);
            int snow = sound.Count(HarborCue.Snow);
            Need(snow >= 3, "Winter footsteps should use the winter clip bank");
            Debug.Log($"SPROUT_AUDIO_ROUTE grass={grass} snow={snow} water=1 hoe=1 harvest=1 coins=1 muted=true playing={enginePlaying}");
        }

        IEnumerator CheckSoundscape()
        {
            var world = game.World;
            var farm = game.State;
            int savedDay = farm.day;
            float savedMinute = farm.minutesSinceDawn;
            var river = GameObject.Find("Harbor river ambience").GetComponent<AudioSource>();
            var birds = GameObject.Find("Harbor birds ambience").GetComponent<AudioSource>();
            var insects = GameObject.Find("Harbor night ambience").GetComponent<AudioSource>();
            var rain = GameObject.Find("Harbor rain ambience").GetComponent<AudioSource>();
            var rainFilter = rain.GetComponent<AudioLowPassFilter>();
            var output = new float[1024];
            AudioListener.GetOutputData(output, 0); // Start the mix history before measuring it.
            Need(world.Sound.AmbienceEnabled && river.loop && birds.loop && insects.loop && rain.loop, "Enable the four ambience loops");

            game.Warp(new Vector3(-5, 0, -4));
            yield return new WaitForSecondsRealtime(1);
            Need(!river.isPlaying && birds.isPlaying && !insects.isPlaying && !rain.isPlaying, "Clear morning in the fields");
            game.Warp(FishingCatalog.Current.spots[0].StandingPoint);
            yield return new WaitForSecondsRealtime(1);
            float shoreGain = river.volume;
            float audible = ListenerRms(output);
            Need(river.isPlaying && shoreGain > .24f && audible > .0005f && audible < .3f, $"River loop at the bank: playing={river.isPlaying}, gain={shoreGain:F3}, listener RMS={audible:F5}");

            farm.minutesSinceDawn = 21 * 60 - FarmClock.Dawn;
            yield return new WaitForSecondsRealtime(1.35f);
            Need(insects.isPlaying && !birds.isPlaying && river.isPlaying, "Night insects replace birds after dusk");

            game.Hud.Open(ScreenPanel.Controls);
            yield return ClickVisible("切换环境声");
            yield return new WaitForSecondsRealtime(.25f);
            float muted = ListenerRms(output);
            Need(!world.Sound.AmbienceEnabled && world.Sound.EffectsEnabled && !river.isPlaying && !birds.isPlaying &&
                !insects.isPlaying && !rain.isPlaying && muted < .0001f, "Ambience mute leaves the one-shot bus enabled");
            yield return ClickVisible("切换环境声");
            yield return ClickVisible("Close");
            Need(world.Sound.AmbienceEnabled, "Ambience can be re-enabled independently");

            do { farm.day++; } while (!farm.IsRainy);
            farm.minutesSinceDawn = savedMinute;
            world.Refresh(farm);
            game.Warp(world.Door + Vector3.back * .65f);
            yield return new WaitForSecondsRealtime(1.1f);
            float outside = rain.volume;
            float outdoorCutoff = rainFilter.cutoffFrequency;
            Need(rain.isPlaying && outside > .3f && outdoorCutoff >= 11500f, "Rain bed begins outdoors on a rainy day");
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "Enter the cottage through its normal doorway");
            yield return ClickVisible("进屋");
            yield return new WaitForSecondsRealtime(1.25f);
            float inside = rain.volume;
            float indoorCutoff = rainFilter.cutoffFrequency;
            Need(game.InsideCottage && rain.isPlaying && inside > .04f && inside < outside * .45f &&
                indoorCutoff < 1400f && !birds.isPlaying && !river.isPlaying, "The roof muffles rain and screens outdoor wildlife");

            game.Warp(world.Cottage.Door + Vector3.forward * .35f);
            game.Player.rotation = Quaternion.Euler(0, 180, 0);
            Need(game.Interact() && !game.InsideCottage, "Step back outside to restore the rain mix");
            yield return new WaitForSecondsRealtime(1.15f);
            Need(rain.volume > .3f && rainFilter.cutoffFrequency >= 11500f, "Leaving the cottage restores outdoor rain");
            farm.day = savedDay;
            farm.minutesSinceDawn = savedMinute;
            world.Refresh(farm);
            Debug.Log(FormattableString.Invariant($"SPROUT_SOUNDSCAPE river={shoreGain:F3} listenerRms={audible:F4} mutedRms={muted:F4} rainOutside={outside:F3} rainInside={inside:F3} cutoffOutside={outdoorCutoff:F0} cutoffInside={indoorCutoff:F0} night=true"));
        }

        static float ListenerRms(float[] samples)
        {
            AudioListener.GetOutputData(samples, 0);
            float power = 0f;
            foreach (float sample in samples) power += sample * sample;
            return Mathf.Sqrt(power / samples.Length);
        }

        void CheckFishingCues()
        {
            var sound = game.World.Sound;
            game.Warp(FishingCatalog.Current.spots[0].StandingPoint);
            game.SelectTool(GardenTool.Fish);
            Need(game.Interact() && game.ActiveCast != null, "Cast a fishing line at the bank");
            var cast = game.ActiveCast;
            game.TickFishing(FishingCast.CastSeconds + .01f);
            Need(cast.Phase == FishingPhase.Waiting && sound.Count(HarborCue.FloatSplash) == 1 &&
                sound.Count(HarborCue.FishBite) == 0, "Only the water contact cue fires when the float hits the river");
            game.TickFishing(cast.Cadence.BiteAt);
            game.TickFishing(.01f);
            Need(cast.Phase == FishingPhase.Bite && sound.Count(HarborCue.FishBite) == 1 &&
                sound.Count(HarborCue.FishLanded) == 0, "Bite cue plays once when the reel window opens");
            Need(game.Interact() && cast.Phase == FishingPhase.Reeling && sound.Count(HarborCue.FishLanded) == 1,
                "Successful reel plays the catch cue");
            game.TickFishing(FishingCast.ReelSeconds + .02f);
            Need(game.ActiveCast == null && sound.Count(HarborCue.FishLanded) == 1, "The next frame cannot repeat the catch cue");
            Debug.Log($"SPROUT_FISH_AUDIO mode={game.FishingMethod} splash=1 bite=1 landed=1");
        }
    }
}
