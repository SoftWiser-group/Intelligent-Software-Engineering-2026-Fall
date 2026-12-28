using System;
using System.Collections;
using System.IO;
using SproutHarbor.Experiments;
using UnityEngine;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        static void CheckSeasonDate(int day,int year,int season,int dayOfSeason)
        {
            var dialogue=DialogueSeason.ForDay(day);
            var calendar=FarmCalendar.On(day);
            Need(dialogue.Year==year && (int)dialogue.Season==season && dialogue.DayOfSeason==dayOfSeason &&
                dialogue.DaysRemaining==28-dayOfSeason,"dialogue calendar disagreed with the expected date for "+day);
            Need(calendar.Year==year && calendar.Index==season && calendar.Day==dayOfSeason,
                "farm calendar disagreed with the expected date for "+day);
            var tomorrow=FarmCalendar.Tomorrow(day);
            var following=FarmCalendar.On(day==int.MaxValue ? day : day+1);
            Need(tomorrow.Year==following.Year && tomorrow.Index==following.Index && tomorrow.Day==following.Day &&
                tomorrow.Rain==following.Rain,"forecast and following calendar day diverged for "+day);
        }

        static void CompareSeasonRules()
        {
            int absolute=1;
            for(int year=1;year<=4;year++)
                for(int season=0;season<4;season++)
                    for(int day=1;day<=28;day++)
                        CheckSeasonDate(absolute++,year,season,day);
            CheckSeasonDate(int.MaxValue,19173962,0,15);

            foreach(int invalid in new[]{int.MinValue,0})
            {
                bool rejected=false;
                try{DialogueSeason.ForDay(invalid);}
                catch(ArgumentOutOfRangeException){rejected=true;}
                Need(rejected,"dialogue calendar did not reject an invalid date");
                var fixedDay=FarmCalendar.On(invalid);
                var next=FarmCalendar.Tomorrow(invalid);
                Need(fixedDay.Year==1 && fixedDay.Index==0 && fixedDay.Day==1 && next.Year==1 && next.Index==0 && next.Day==2,
                    "farm calendar did not recover an invalid date to spring 1");
            }
            Need(FarmCalendar.On(113).Label=="2年 春日 01" && FarmCalendar.On(29).WeatherLabel=="夏雨",
                "the returning spring or incoming summer shower lost its player-facing label");
            // Both date calculations use the same oracle; the premium is a separate design choice.
            var features=new[]{"radish","strawberry","pumpkin","mandarin"};
            var basePrices=new[]{4,6,15,5};
            var expected=new[]{5,8,19,6};
            for(int i=0;i<features.Length;i++)
            {
                var date=DialogueSeason.ForDay(1+i*28);
                Need(date.FeaturedProduceId==features[i] && date.SalePrice(features[i],basePrices[i])==expected[i]
                    && date.SalePrice("radish_soup",11)==11,"seasonal featured-price rule changed");
            }
            Debug.Log("SPROUT_SEASON_COMPARE dates=449 years=4 max=19173962,0,15 forecastMatches=true invalid=throw,clamp prices=5,8,19,6");
        }

        void CheckSeasonFarm()
        {
            string directory=Path.Combine(Application.temporaryCachePath,"harbor-check",Guid.NewGuid().ToString("N"));
            Directory.CreateDirectory(directory);
            string path=Path.Combine(directory,"legacy.json");
            try
            {
                // A v1 farm only records its absolute day. Write the old shape before using the normal reader.
                File.WriteAllText(path,"{\"version\":1,\"day\":28,\"coins\":37,\"deliveryDay\":3,\"stock\":[{\"id\":\"radish\",\"produce\":2}],\"plots\":[{\"tilled\":true,\"crop\":\"pumpkin\"},{\"tilled\":true,\"wet\":true,\"crop\":\"pumpkin\"},{\"tilled\":true}]}");
                var store=new FarmSave(path);
                var farm=store.Read(game.State.crops);
                Need(farm.day==28 && !farm.IsRainy && farm.RainTomorrow && !farm.plots[0].wet && farm.plots[1].wet,
                    "spring 28 legacy farm did not recover its two different soil states");
                farm.Sleep();
                Need(farm.day==29 && farm.IsRainy && !farm.RainTomorrow && farm.plots[0].nights==0 && farm.plots[1].nights==1
                    && farm.plots[0].wet && farm.plots[1].wet && farm.plots[2].wet && !farm.plots[3].wet,
                    "first summer rain grew dry crops too early or watered unworked soil");
                store.Write(farm);farm=store.Read(game.State.crops);
                Need(farm.day==29 && farm.plots[0].wet && farm.plots[0].nights==0 && farm.plots[1].nights==1
                    && farm.DishCount("radish_soup")==0,"reading the rain day changed farm progress");
                farm.Sleep();
                store.Write(farm);farm=store.Read(game.State.crops);
                Need(farm.day==30 && !farm.IsRainy && !farm.plots[0].wet && !farm.plots[1].wet
                    && farm.plots[0].nights==1 && farm.plots[1].nights==2 && farm.coins==37 && farm.Item("radish").produce==2,
                    "summer 2 did not preserve growth from the wet summer night");
                farm.day=int.MaxValue;farm.Bind(game.State.crops);
                bool wet=farm.plots[0].wet;int nights=farm.plots[0].nights;
                Need(farm.Sleep()==0 && farm.day==int.MaxValue && farm.IsRainy==farm.RainTomorrow &&
                    farm.plots[0].wet==wet && farm.plots[0].nights==nights,"a terminal-day sleep advanced state");
                Debug.Log("SPROUT_SEASON_FARM legacyDay=28 summerRain=29 summerClear=30 dryGrowth=0,1 wetGrowth=1,2 reload=true wallet=37 terminalSleep=false");
            }
            finally
            {
                foreach(string suffix in new[]{"",".tmp",".bak"})if(File.Exists(path+suffix))File.Delete(path+suffix);
                Directory.Delete(directory);
            }
        }

        IEnumerator CheckSeasons()
        {
            CompareSeasonRules();
            CheckSeasonFarm();
            var names=new[]{"56-SeasonSpring","57-SeasonSummer","58-SeasonAutumn","59-SeasonWinter"};
            if(!Array.Exists(names,CaptureRequested))yield break;
            Need(!game.World.RainVisible && !game.State.IsRainy,"season plates need a clear day in the playthrough");
            var eye=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var position=eye.transform.position;
            var rotation=eye.transform.rotation;
            float size=eye.orthographicSize,rate=Time.timeScale;
            string look=HarborSceneLooks.Current.id;
            bool enabledBefore=game.enabled,hud=canvas.enabled,styled=HarborLighting.Stylized;
            int dayBefore=game.State.day,captured=0;
            try
            {
                game.enabled=false;canvas.enabled=false;Time.timeScale=0;
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("wuthering");
                HarborSceneLooks.SetRain(false);
                var focus=new Vector3(-.5f,.78f,1.05f);
                var offset=new Vector3(6.4f,12.5f,-15f);
                eye.transform.SetPositionAndRotation(focus+offset,Quaternion.LookRotation(-offset));
                eye.orthographicSize=5.25f;
                for(int season=0;season<names.Length;season++)
                {
                    if(!CaptureRequested(names[season]))continue;
                    game.World.RefreshSeason(1+season*28);
                    yield return rendered;
                    WritePlayerPicture(names[season]);
                    captured++;
                }
            }
            finally
            {
                game.World.RefreshSeason(game.State.day);HarborSceneLooks.SetRain(game.State.IsRainy);
                HarborSceneLooks.Apply(look);HarborLighting.Apply(styled);
                eye.transform.SetPositionAndRotation(position,rotation);eye.orthographicSize=size;
                Time.timeScale=rate;canvas.enabled=hud;game.enabled=enabledBefore;
            }
            Need(game.State.day==dayBefore && HarborSceneLooks.Current.id==look,"season comparison changed the playthrough");
            Debug.Log($"SPROUT_SEASON_PLATES count={captured} look=wuthering clear=true restored=true screen={Screen.width}x{Screen.height}");
        }
    }
}
