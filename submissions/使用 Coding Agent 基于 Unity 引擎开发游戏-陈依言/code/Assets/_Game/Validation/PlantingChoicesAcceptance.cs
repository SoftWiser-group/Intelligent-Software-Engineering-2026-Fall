using System;
using System.Collections;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        static readonly int[] ChoiceBeds = {4, 5};

        IEnumerator ChoiceSnapshot(string name)
        {
            if (!CaptureRequested(name)) yield break;
            var middle = (HarborWorld.Center(ChoiceBeds[0])+HarborWorld.Center(ChoiceBeds[1]))*.5f;
            float zoom = game.World.View.orthographicSize;
            game.World.SetZoom(3.4f);
            try
            {
                game.Warp(middle + new Vector3(.58f,0,-1.52f));
                game.Player.rotation = Quaternion.LookRotation(middle-new Vector3(game.Player.position.x,0,game.Player.position.z));
                testPointer.position = new Vector2(-200,-200);
                yield return Picture(name);
            }
            finally
            {
                game.World.SetZoom(zoom);
                game.World.Frame(game.Player.position,true);
            }
        }

        static string ChoiceTag(Crop crop) => "PlantTag"+char.ToUpperInvariant(crop.id[0])+crop.id.Substring(1);

        void CheckChoiceNote(string text)
        {
            var note = GameObject.Find("早市便笺");
            Need(note && Array.Exists(note.GetComponentsInChildren<Text>(), t=>t.text.Contains(text)),
                "market note missing "+text);
        }

        IEnumerator CheckPlantingChoices()
        {
            bool berries=HarborGame.Flag("-harbor-choice-berries");
            string route=berries?"berries":"mixed";
            float originalDelta=Time.captureDeltaTime;
            Time.captureDeltaTime=1f/30f;
            yield return null;
            var module=EventSystem.current.GetComponent<StandaloneInputModule>();
            Need(module,"missing normal uGUI input module");
            var originalInput=module.inputOverride;
            testPointer=gameObject.AddComponent<HarborStudyPointer>();
            testPointer.position=new Vector2(-200,-200);
            module.inputOverride=testPointer;
            try
            {
                Need(Screen.width==1600 && Screen.height==900,"planting choices require the native 1600x900 check");
                var farm=game.State;
                Need(game.IsMarketSlice && farm.day==28 && farm.coins==4 && farm.TodayOrder?.id=="soup_cart" && farm.HasRowCan,
                    "seed choices must start on the actual isolated spring market slice");
                yield return Work(4,GardenTool.Pick);
                yield return Work(5,GardenTool.Pick);
                yield return Work(9,GardenTool.Pick);
                Kitchen();
                yield return ClickVisible("烹饪萝卜清汤");
                game.Hud.Close();
                AtOrderBoard();
                yield return ClickVisible("交付今日订单");
                int paid=farm.OrderPaymentToday;
                Need(game.SlicePaid && paid==33 && farm.coins==37 && farm.Item("radish").produce==0 && farm.Item("pumpkin").produce==0,
                    "market morning failed to exchange the opening harvest for 33 coins");
                game.Hud.Close();

                Crop[] crops={farm.Definition(berries?"strawberry":"radish"),farm.Definition(berries?"strawberry":"pumpkin")};
                Trade();
                foreach(var crop in farm.fieldCrops)
                {
                    var label=GameObject.Find("收成行情-"+crop.id);
                    string offer=label ? label.GetComponent<Text>().text : string.Empty;
                    Need(offer.Contains($"湿土{crop.nights}晚") && offer.Contains($"卖{crop.sell}枚/个")
                        && (!crop.RepeatHarvest || offer.Contains($"每{crop.regrowNights}晚再收")),
                        "shop row did not disclose the harvest terms for "+crop.id);
                }
                foreach(var crop in crops) yield return ClickVisible("购买"+crop.name+"种");
                int seedCost=37-farm.coins;
                Need(seedCost==(berries?24:10),"two single bags debited the wrong amount");
                game.Hud.Close();
                Need(game.SliceStage==MarketSliceStage.Replant && game.SliceSownPlots().planted==0,
                    "the opening plants were counted as the player's new planting");
                for(int i=0;i<crops.Length;i++)
                {
                    var crop=crops[i];
                    game.OpenFieldPanel(ScreenPanel.Bag);
                    yield return ClickVisible("选用"+crop.name+"种");
                    Need(game.Tool==GardenTool.Seed && game.Seed.id==crop.id && game.Hud.Panel==ScreenPanel.None,
                        "bag did not equip "+crop.id);
                    CheckChoiceNote(crop.name);
                    yield return Work(ChoiceBeds[i],GardenTool.Seed);
                    var marker=game.World.SeedMarkerAt(ChoiceBeds[i]);
                    Need(farm.plots[ChoiceBeds[i]].crop==crop.id && marker && marker.gameObject.activeInHierarchy && marker.name==ChoiceTag(crop),
                        "wrong seed or field label for "+crop.id);
                    Need(game.SliceSownPlots().planted==i+1,"newly sown plot count differs from actions");
                    if(i==0)Need(game.SliceStage==MarketSliceStage.Replant,"plan dropped the remaining bag");
                }
                Need(game.SliceStage==MarketSliceStage.Water && game.SliceSownPlots().dry==2,
                    "the two newly sown beds were not marked for watering");
                game.SelectTool(GardenTool.Water);
                yield return TapWater(ChoiceBeds[0]);
                Need(game.SliceStage==MarketSliceStage.Water && game.SliceSownPlots().dry==1,"partly watered beds marked complete");
                yield return TapWater(ChoiceBeds[1]);
                Need(game.SliceStage==MarketSliceStage.Enjoy && game.SliceSownPlots().dry==0,"watering both beds did not finish the day");
                if(!berries)yield return ChoiceSnapshot("74-MixedSeedTags");

                int firstSaleDay=0,gross=0,harvested=0,repeatedPick=0,dawnGrown=0;
                int grossD32=0,walletD32=0,grossD34=0,walletD34=0,harvestD34=0;
                for(int targetDay=29;targetDay<=36;targetDay++)
                {
                    yield return SleepAndCheckMorning();
                    Need(farm.day==targetDay,"home did not advance one day");
                    if(targetDay==29)
                    {
                        var progress=game.SliceSownPlots();
                        dawnGrown=progress.grown;
                        Need(farm.IsRainy && FarmCalendar.On(farm.day).Index==1 && progress.planted==2 && dawnGrown==2
                            && game.SliceStage==MarketSliceStage.Dawn,"the first summer shower did not show both new sprouts");
                        CheckChoiceNote("2 / 2");
                        foreach(int bed in ChoiceBeds)
                            Need(farm.plots[bed].nights==1 && farm.plots[bed].wet && !game.World.SeedMarkerAt(bed),
                                "new seed marker did not give way to the first wet night's crop");

                        int mask=(1<<ChoiceBeds[0])|(1<<ChoiceBeds[1]);
                        var sprouts=game.World.Sprouts;
                        Need((sprouts.Pending&mask)==mask && sprouts.Playing==0,"the sprouts started before the farmer reached the bed");
                        Vector3 first=HarborWorld.Center(ChoiceBeds[0]), second=HarborWorld.Center(ChoiceBeds[1]);
                        Vector3 pivot=game.World.PlantAt(ChoiceBeds[0]).position;
                        game.Warp((first+second)*.5f+Vector3.back*.90f);
                        for(int frame=0;frame<6 && (sprouts.Playing&mask)!=mask;frame++)yield return null;
                        Need((sprouts.Playing&mask)==mask && game.World.PlantAt(ChoiceBeds[0]).localScale.x<1.27f,
                            "the two first-night sprouts did not start from a folded pose");

                        if(berries)
                        {
                            game.Reload();farm=game.State;
                            Need((sprouts.Pending|sprouts.Playing|sprouts.Finished)==0,"reload replayed the sprouting cue");
                        }
                        else
                        {
                            for(int frame=0;frame<60 && (sprouts.Finished&mask)!=mask;frame++)yield return null;
                            Need((sprouts.Finished&mask)==mask && sprouts.Playing==0,"sprouting cue did not finish");
                        }

                        Need(game.World.PlantAt(ChoiceBeds[0]).position==pivot,"sprouting displaced the root");
                        foreach(int bed in ChoiceBeds)
                            Need(game.World.PlantAt(bed).localScale==Vector3.one*1.27f && farm.plots[bed].nights==1 && farm.plots[bed].wet,
                                "sprouting or reload changed the crop's resting pose or growth state");
                        Debug.Log($"SPROUT_SPROUT_CHOICE route={route} queued=2 approached=2 result={(berries?"reload":"settled")}");
                    }
                    if(targetDay==32)yield return ChoiceSnapshot(berries?"73-BerryHarvest":"72-MixedHarvest");

                    int pickedToday=0;
                    for(int i=0;i<crops.Length;i++)
                    {
                        var crop=crops[i];
                        int bed=ChoiceBeds[i];
                        bool expected=berries ? targetDay>=32 && targetDay%2==0 : targetDay==(i==0?30:32);
                        Need(farm.Ripe(farm.plots[bed])==expected,$"wrong maturity for {crop.id} on day {targetDay}");
                        if(!expected)continue;
                        int prior=farm.Item(crop.id).produce;
                        yield return Work(bed,GardenTool.Pick);
                        Need(farm.Item(crop.id).produce==prior+1 && !farm.Ripe(farm.plots[bed]),
                            "each ripe bed must give exactly one item");
                        yield return Work(bed,GardenTool.Pick);
                        repeatedPick+=farm.Item(crop.id).produce-prior-1;
                        Need(repeatedPick==0,"a second pick created produce");
                        Need(berries ? farm.plots[bed].plantRegrowing : string.IsNullOrEmpty(farm.plots[bed].crop),
                            "harvest did not clear an annual or retain its berry plant");
                        pickedToday++; harvested++;
                    }

                    if(pickedToday>0)
                    {
                        if(firstSaleDay==0)firstSaleDay=targetDay;
                        int before=farm.coins,quoted=0;
                        Trade();
                        foreach(var crop in farm.fieldCrops)
                        {
                            int count=farm.Item(crop.id).produce;
                            for(int n=0;n<count;n++) yield return ClickVisible($"卖出一个{crop.name}    +{crop.sell} 枚");
                            quoted+=count*crop.sell;
                            Need(farm.Item(crop.id).produce==0,"sold produce remained in the basket");
                        }
                        Need(farm.coins-before==quoted,"actual wallet and displayed unit prices differ");
                        gross+=farm.coins-before;
                        game.Hud.Close();
                    }

                    if(targetDay==32){grossD32=gross;walletD32=farm.coins;}
                    if(targetDay==34){grossD34=gross;walletD34=farm.coins;harvestD34=harvested;}
                    if(targetDay<36)
                    {
                        game.SelectTool(GardenTool.Water);
                        foreach(int bed in ChoiceBeds)
                            if(!string.IsNullOrEmpty(farm.plots[bed].crop) && !farm.plots[bed].wet) yield return TapWater(bed);
                    }
                }

                int walletD36=farm.coins;
                Need(firstSaleDay==(berries?32:30) && grossD32==(berries?12:19) && walletD32==(berries?25:46)
                    && grossD34==(berries?24:19) && walletD34==(berries?37:46) && harvestD34==(berries?4:2)
                    && gross==(berries?36:19) && walletD36==(berries?49:46) && harvested==(berries?6:2),
                    "wet-night maturity, sales or remaining wallet changed");
                game.Reload();
                Need(game.State.day==36 && game.State.coins==walletD36,"reloading replayed an overnight or sale");
                foreach(var crop in crops)Need(game.State.Item(crop.id).produce==0,"sold harvest returned on reload");
                Debug.Log($"SPROUT_PLANTING_CHOICE route={route} paid={paid} seedCost={seedCost} firstSaleDay={firstSaleDay} grossD32={grossD32} grossD34={grossD34} harvestD34={harvestD34} walletD32={walletD32} walletD34={walletD34} dawnGrown={dawnGrown} repeatedPick={repeatedPick} reload=true grossD36={gross} walletD36={walletD36} screen={Screen.width}x{Screen.height}");
            }
            finally
            {
                module.inputOverride=originalInput;
                Destroy(testPointer);
                testPointer=null;
                Time.captureDeltaTime=originalDelta;
            }
        }
    }
}
