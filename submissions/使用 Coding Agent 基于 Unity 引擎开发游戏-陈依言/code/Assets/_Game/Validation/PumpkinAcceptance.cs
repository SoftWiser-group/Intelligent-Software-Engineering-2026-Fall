using System;
using System.Collections;
using UnityEngine;
using UnityEngine.UI;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        static readonly string[] PumpkinModels = { null, "PumpkinSprout", "PumpkinFlower", "PumpkinYoung", "PumpkinRipe" };
        static readonly string[] PumpkinStills = { null, "37-PumpkinSprout", "38-PumpkinFlower", "39-PumpkinYoung", "40-PumpkinRipe" };

        MeshRenderer CheckPumpkinBed(int cell, int nights)
        {
            var farm = game.State;
            var plot = farm.plots[cell];
            var crop = farm.Definition(plot.crop);
            string key = PumpkinModels[nights];
            Need(crop != null && crop.id == "pumpkin" && plot.nights == nights && crop.PlantModel(plot) == key
                && farm.Ripe(plot) == (nights == 4), $"pumpkin state mismatch at {cell} on wet night {nights}");

            // Check the active field mesh at this bed, not just the catalog string.
            string expected = key ?? "Seed mound";
            var centre = HarborWorld.Center(cell);
            MeshRenderer match = null;
            int visibleStages = 0;
            foreach (Transform root in game.transform)
            {
                if (!root.gameObject.activeInHierarchy || (root.position - centre).sqrMagnitude > .04f) continue;
                if (root.name != "Seed mound" && Array.IndexOf(PumpkinModels,root.name)<0) continue;
                var mesh = root.GetComponentInChildren<MeshRenderer>();
                if (!mesh || !mesh.enabled) continue;
                visibleStages++;
                if (root.name == expected) match = mesh;
            }
            Need(visibleStages == 1 && match, $"expected only {expected} at cell {cell}, found {visibleStages} visible stages");
            return match;
        }

        IEnumerator FirstPumpkinSeason(int cell)
        {
            yield return Work(cell,GardenTool.Seed);
            CheckPumpkinBed(cell,0);
            for (int nights=1; nights<=4; nights++)
            {
                if (!game.State.plots[cell].wet)
                {
                    if (nights==3) yield return WaterPumpkinFlower(cell);
                    else yield return WaterIfClear(cell);
                }
                yield return SleepAndCheckMorning();
                // Unity retires the old visual at the end of the frame.
                yield return null;
                var mesh = CheckPumpkinBed(cell,nights);
                if (nights==3) CheckFieldFeedback(0,false);
                if (nights==3)
                {
                    int fruit = game.State.Item("pumpkin").produce;
                    int seeds = game.State.Item("pumpkin").seeds;
                    yield return Work(cell,GardenTool.Pick);
                    game.Reload();
                    yield return null;
                    mesh = CheckPumpkinBed(cell,nights);
                    Need(game.State.Item("pumpkin").produce==fruit && game.State.Item("pumpkin").seeds==seeds,
                        "the green fruit was picked, or a failed harvest consumed seeds");
                }
                yield return PumpkinPortrait(PumpkinStills[nights],HarborWorld.Center(cell),.85f,mesh,nights==4);
            }

            var radish = game.State.Definition("radish");
            var berry = game.State.Definition("strawberry");
            string Model(Crop crop,int age,bool regrow=false) =>
                crop.PlantModel(new Plot { crop=crop.id,tilled=true,nights=age,plantRegrowing=regrow });
            Need(Model(radish,0)==null && Model(radish,1)=="RadishSprout" && Model(radish,2)=="RadishRipe"
                && Model(berry,0)==null && Model(berry,1)=="StrawberrySprout" && Model(berry,2)=="StrawberryFlower"
                && Model(berry,3)=="StrawberryYoung" && Model(berry,4)=="StrawberryRipe" && Model(berry,0,true)=="StrawberryFlower"
                && Model(berry,1,true)=="StrawberryYoung" && Model(berry,2,true)=="StrawberryRipe",
                "new stage selection changed the radish or strawberry lifecycle");
            Debug.Log("SPROUT_PUMPKIN_STAGES nights=0,1,2,3,4 juvenilePickBlocked=true reload=true companionCrops=true");
        }

        void CheckFieldFeedback(int expected,bool drops)
        {
            int active=0;
            Mesh firstMesh=null;
            Material firstMaterial=null;
            foreach(Transform part in game.transform)
            {
                if(part.name!="Work feedback" || !part.gameObject.activeInHierarchy) continue;
                var mesh=part.GetComponent<MeshFilter>().sharedMesh;
                var material=part.GetComponent<MeshRenderer>().sharedMaterial;
                if(active==0) { firstMesh=mesh; firstMaterial=material; }
                Need(mesh==firstMesh && material==firstMaterial,"a tool burst made per-particle meshes or materials");
                Need((mesh.name=="Water splash drop")==drops,"wrong tool feedback shape for this action");
                active++;
            }
            Need(active==expected,$"expected {expected} active work-feedback meshes, found {active}");
        }

        IEnumerator WaterPumpkinFlower(int cell)
        {
            const string name="43-PumpkinWatering";
            var centre=HarborWorld.Center(cell);
            game.Warp(centre+Vector3.left*.78f);
            game.SelectTool(GardenTool.Water);
            Need(!game.State.plots[cell].wet && game.BeginWork(cell),"could not water the flowering plot");
            while(game.Working && !game.State.plots[cell].wet) yield return null;
            Need(game.State.plots[cell].wet && game.Working,"missed actual watering contact");
            // At 30 Hz these three ordinary simulation ticks allow drops to leave the spout.
            for(int i=0; i<3; i++) yield return null;
            CheckFieldFeedback(12,true);
            if (!CaptureRequested(name))
            {
                while(game.Working) yield return null;
                yield break;
            }
            var eye=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var pos=eye.transform.position;
            var rot=eye.transform.rotation;
            float zoom=eye.orthographicSize;
            bool enabledGame=game.enabled, enabledCanvas=canvas.enabled;
            try
            {
                game.enabled=false;canvas.enabled=false;
                var aim=centre+new Vector3(-.26f,.71f,0);
                var offset=new Vector3(.47f,.64f,-1f).normalized;
                eye.transform.SetPositionAndRotation(aim+offset*6,Quaternion.LookRotation(-offset));
                eye.orthographicSize=1.24f;
                yield return rendered;
                WritePlayerPicture(name);
            }
            finally
            {
                eye.transform.SetPositionAndRotation(pos,rot);
                eye.orthographicSize=zoom;
                canvas.enabled=enabledCanvas;game.enabled=enabledGame;
            }
            while(game.Working) yield return null;
        }

        IEnumerator PumpkinPortrait(string name,Vector3 centre,float zoom,MeshRenderer plant,bool leafStudy=false)
        {
            if (!CaptureRequested(name)) yield break;
            // Let the real watering/harvest puffs expire before freezing the simulation for a portrait.
            yield return new WaitForSeconds(.55f);
            var eye = game.World.View;
            var canvas = GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var weather = game.GetComponentInChildren<HarborWeatherVisuals>();
            var player = game.Player;
            Vector3 savedPlayer=player.position,savedCamera=eye.transform.position;
            Quaternion savedYaw=player.rotation,savedEye=eye.transform.rotation;
            float oldZoom=eye.orthographicSize;
            bool wasEnabled=game.enabled, hadHud=canvas.enabled, oldLight=HarborLighting.Stylized;
            string oldLook=HarborSceneLooks.Current.id;
            try
            {
                game.Warp(HarborWorld.Center(0)+new Vector3(-2,0,-2));
                game.enabled=false;
                canvas.enabled=false;
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("storybook");
                HarborSceneLooks.SetRain(false);
                weather.SetWeather(false,game.State.Open);
                var aim=centre+Vector3.up*.25f;
                var offset=new Vector3(.48f,.89f,-1).normalized;
                eye.transform.SetPositionAndRotation(aim+offset*6,Quaternion.LookRotation(-offset));
                eye.orthographicSize=zoom;
                yield return Picture(name);
                if (leafStudy) PumpkinLeafReadback.Check(game,plant,shots);
            }
            finally
            {
                game.Warp(savedPlayer);
                player.rotation=savedYaw;
                eye.transform.SetPositionAndRotation(savedCamera,savedEye);
                eye.orthographicSize=oldZoom;
                HarborSceneLooks.Apply(oldLook);
                HarborSceneLooks.SetRain(game.State.IsRainy);
                weather.SetWeather(game.State.IsRainy,game.State.Open);
                HarborLighting.Apply(oldLight);
                canvas.enabled=hadHud;
                game.enabled=wasEnabled;
            }
        }

        IEnumerator ComparePumpkinBeds()
        {
            const int watered=0, missed=1;
            var farm=game.State;
            // Existing plots and the ordinary rain calendar are left intact. Begin on a dry morning.
            for (int day=0; day<28 && (farm.IsRainy || farm.plots[missed].wet); day++) yield return SleepAndCheckMorning();
            Need(!farm.IsRainy && !farm.plots[missed].wet,"paired seeds require one genuinely dry first night");
            var stock=farm.Item("pumpkin");
            int startingSeeds=stock.seeds, startingFruit=stock.produce;
            var crop=farm.Definition("pumpkin");
            Trade();
            yield return ClickVisible($"购买{crop.name}种");
            yield return ClickVisible($"购买{crop.name}种");
            game.Hud.Close();
            Need(stock.seeds==startingSeeds+2,"the market should supply two actual pumpkin seeds");
            game.Hud.Open(ScreenPanel.Bag);
            yield return ClickVisible("选用南瓜种");
            int planted=farm.day;
            foreach (int cell in new[]{watered,missed})
            {
                Need(string.IsNullOrEmpty(farm.plots[cell].crop) && !farm.HasSprinkler(cell),"comparison bed occupied");
                if (!farm.plots[cell].tilled) yield return Work(cell,GardenTool.Hoe);
                yield return Work(cell,GardenTool.Seed);
            }
            Need(stock.seeds==startingSeeds && !farm.plots[missed].wet,"dry comparison seed or seed count incorrect");
            for(int night=1; night<=4; night++)
            {
                if (!farm.plots[watered].wet) yield return Work(watered,GardenTool.Water);
                if (night>1 && !farm.plots[missed].wet) yield return Work(missed,GardenTool.Water);
                yield return SleepAndCheckMorning();
                yield return null;
                CheckPumpkinBed(watered,night);
                CheckPumpkinBed(missed,night-1);
            }
            Need(farm.day-planted==4,"the neighbouring crops must have the same calendar age");
            game.SelectTool(GardenTool.Pick);
            game.World.SetZoom(HarborWorld.DefaultZoom);
            var station=HarborWorld.Center(missed)+new Vector3(.93f,0,-.04f);
            game.Warp(station);
            game.World.Frame(game.Player.position,true);
            testPointer.position=game.World.View.WorldToScreenPoint(HarborWorld.Center(missed));
            for(int i=0;i<3;i++) yield return null;
            var hint=FieldWidget("Action prompt").GetComponentInChildren<Text>(true);
            Need(hint && hint.isActiveAndEnabled && hint.text.Contains("南瓜") && hint.text.Contains("幼果"),
                "pointing at the real younger bed did not show its crop phase: "+(hint?hint.text:"(missing)"));
            var mesh=CheckPumpkinBed(missed,3);
            float low=float.PositiveInfinity, high=float.NegativeInfinity;
            var bounds=mesh.bounds;
            for(int corner=0; corner<8; corner++)
            {
                var sign=new Vector3((corner&1)==0?-1:1,(corner&2)==0?-1:1,(corner&4)==0?-1:1);
                var point=bounds.center+Vector3.Scale(sign,bounds.extents);
                float screenY=game.World.View.WorldToScreenPoint(point).y;
                low=Mathf.Min(low,screenY);high=Mathf.Max(high,screenY);
            }
            int pixels=Mathf.RoundToInt(high-low);
            yield return Picture("41-PumpkinFieldPair");
            yield return PumpkinPortrait("42-PumpkinPairClose",(HarborWorld.Center(watered)+HarborWorld.Center(missed))*.5f,1.03f,mesh);
            yield return Work(missed,GardenTool.Pick);
            Need(farm.plots[missed].nights==3 && stock.produce==startingFruit,"same-age green fruit paid out early");
            yield return Work(watered,GardenTool.Pick);
            CheckFieldFeedback(12,false);
            Need(string.IsNullOrEmpty(farm.plots[watered].crop) && stock.produce==startingFruit+1,"ripe squash did not pay once and leave an empty bed");
            game.Reload();
            yield return null;
            Need(string.IsNullOrEmpty(game.State.plots[watered].crop) && game.State.Item(crop.id).produce==startingFruit+1,
                "reloading duplicated the harvested squash");
            CheckPumpkinBed(missed,3);
            CheckFieldFeedback(0,false);
            Debug.Log("SPROUT_PUMPKIN_SPLASH count=12 sharedMesh=true sharedMaterial=true harvestRestored=true dawnCleared=true reloadCleared=true");
            Debug.Log($"SPROUT_PUMPKIN_PAIR elapsed=4 watered=4 skipped=3 harvested=1 immature=0 fieldBoundsHeightPx={pixels} screen={Screen.width}x{Screen.height}");
        }
    }
}
