using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance : MonoBehaviour
    {
        HarborGame game;
        HarborStudyPointer testPointer;
        readonly WaitForEndOfFrame rendered=new();
        string shots;
        HashSet<string> selectedStills;
        bool CaptureRequested(string name) => !string.IsNullOrEmpty(shots) && (selectedStills==null || selectedStills.Contains(name));
        static void Need(bool condition,string reason){if(!condition)throw new InvalidOperationException(reason);}
        IEnumerator Start()
        {
            game=GetComponent<HarborGame>();shots=HarborGame.Arg("-harbor-stills");
            var only=HarborGame.Arg("-harbor-only-stills");
            if(!string.IsNullOrEmpty(only))selectedStills=new HashSet<string>(only.Split(','),StringComparer.Ordinal);
            bool choices=HarborGame.Flag("-harbor-slice-choices-check");
            bool foreground=HarborGame.Flag("-harbor-foreground-study");
            bool harvestFocus=HarborGame.Flag("-harbor-harvest-focus-check");
            bool dawn=HarborGame.Flag("-harbor-dawn-check");
            bool rainwear=HarborGame.Flag("-harbor-rainwear-check");
            bool wardrobe=HarborGame.Flag("-harbor-wardrobe-check");
            bool ranch=HarborGame.Flag("-harbor-ranch-check");
            bool aquarium=HarborGame.Flag("-harbor-aquarium-check");
            bool garden=HarborGame.Flag("-harbor-garden-check");
            bool workshop=HarborGame.Flag("-harbor-workshop-check");
            bool resident=HarborGame.Flag("-harbor-resident-check");
            bool pasture=HarborGame.Flag("-harbor-pasture-check");
            bool winter=HarborGame.Flag("-harbor-winter-check");
            bool cottage=HarborGame.Flag("-harbor-cottage-check");
            bool window=HarborGame.Flag("-harbor-window-check");
            bool insect=HarborGame.Flag("-harbor-insect-check");
            bool sound=HarborGame.Flag("-harbor-audio-check");
            var stack=new Stack<IEnumerator>();
            stack.Push(window ? CheckCottageWindow() : insect ? CheckInsects() : cottage ? CheckCottage() : sound ? CheckSound() : winter ? CheckWinter() : pasture ? CheckPasture() : resident ? CheckResident() : workshop ? CheckWorkshop() : garden ? CheckGarden() : aquarium ? CheckAquarium() : ranch ? CheckRanch() : wardrobe ? CheckWardrobe() : rainwear ? CheckRainwear() : dawn ? CheckDawn() : foreground ? CheckForegroundCutaway() :
                harvestFocus ? CheckHarvestFocus() : choices ? CheckPlantingChoices() : Check());
            while(stack.Count>0)
            {
                object next=null;bool advance=false;
                try{advance=stack.Peek().MoveNext();if(advance)next=stack.Peek().Current;}
                catch(Exception e){Debug.LogError("SPROUT_CHECK_FAILED "+e);Application.Quit(1);yield break;}
                if(!advance){stack.Pop();continue;}
                if(next is IEnumerator child){stack.Push(child);continue;}
                yield return next;
            }
            if(window)Debug.Log($"SPROUT_WINDOW_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(insect)Debug.Log($"SPROUT_INSECT_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(cottage)Debug.Log($"SPROUT_COTTAGE_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(sound)Debug.Log($"SPROUT_AUDIO_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(winter)Debug.Log($"SPROUT_WINTER_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(pasture)Debug.Log($"SPROUT_PASTURE_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(resident)Debug.Log($"SPROUT_RESIDENT_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(workshop)Debug.Log($"SPROUT_WORKSHOP_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(garden)Debug.Log($"SPROUT_GARDEN_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(aquarium)Debug.Log($"SPROUT_AQUARIUM_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(ranch)Debug.Log($"SPROUT_RANCH_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(wardrobe)Debug.Log($"SPROUT_WARDROBE_VERIFIED screen={Screen.width}x{Screen.height}");
            else if(rainwear)Debug.Log("SPROUT_RAINWEAR_VERIFIED");
            else if(dawn)Debug.Log("SPROUT_DAWN_VERIFIED");
            else if(foreground)Debug.Log("SPROUT_FOREGROUND_VERIFIED");
            else if(harvestFocus)Debug.Log("SPROUT_HARVEST_FOCUS_VERIFIED");
            else if(choices)Debug.Log("SPROUT_PLANTING_CHOICES_VERIFIED");
            else Debug.Log("SPROUT_PLAY_VERIFIED movement reach locked-cell planting watering overnight recovery harvest delivery market pumpkin furniture shipping cooking sales orchard regrowth weather forecast rainwater strawberry replacement sprinklers");
            Application.Quit(0);
        }
        IEnumerator Work(int cell,GardenTool tool,bool warp=true)
        {
            game.SelectTool(tool);
            if(warp)game.Warp(HarborWorld.Center(cell)+new Vector3(0,0,-.76f));
            Need(game.BeginWork(cell),"cannot tend plot "+cell+" with "+tool);
            for(int i=0;i<100&&game.Working;i++)yield return null;
            Need(!game.Working,"unfinished tool action");
        }
        IEnumerator WaterIfClear(int cell)
        {
            if(game.State.IsRainy)
                Need(game.State.plots[cell].wet,"rain missed tilled plot "+cell);
            else
                yield return Work(cell,GardenTool.Water);
        }

        void Press(string caption)
        {
            var btn=Array.Find(FindObjectsByType<Button>(FindObjectsSortMode.None),b=>b.gameObject.name.StartsWith(caption,StringComparison.Ordinal)&&b.interactable);
            Need(btn,"button unavailable "+caption);btn.onClick.Invoke();
        }
        Button NamedButton(string name)
        {
            return Array.Find(FindObjectsByType<Button>(FindObjectsSortMode.None), b=>b.name==name);
        }
        IEnumerator ScrollIntoView(string name)
        {
            var button=NamedButton(name);
            Need(button && button.interactable,"disabled or absent button "+name);
            var rect=(RectTransform)button.transform;
            var scroll=button.GetComponentInParent<ScrollRect>();
            var pointer=new PointerEventData(EventSystem.current);
            var hits=new List<RaycastResult>();
            for(int step=0;step<45;step++)
            {
                yield return rendered;
                pointer.position=RectTransformUtility.WorldToScreenPoint(null,rect.TransformPoint(rect.rect.center));
                hits.Clear();
                EventSystem.current.RaycastAll(pointer,hits);
                if(hits.Count>0 && hits[0].gameObject.GetComponentInParent<Button>()==button)
                {
                    testPointer.position=pointer.position;
                    yield break;
                }
                if(!scroll)break;
                Vector2 center=RectTransformUtility.WorldToScreenPoint(null,scroll.viewport.TransformPoint(scroll.viewport.rect.center));
                testPointer.position=center;
                testPointer.Wheel(pointer.position.y<center.y?-1:1);
                yield return null;
            }
            Need(false,"no reachable pointer target for "+name);
        }
        IEnumerator ClickVisible(string name)
        {
            yield return ScrollIntoView(name);
            var target=NamedButton(name);
            bool clicked=false;
            target.onClick.AddListener(()=>clicked=true);
            testPointer.Click();
            for(int i=0;i<8&&!clicked;i++)yield return null;
            Need(clicked,"uGUI did not deliver click to "+name+" at "+testPointer.position);
            yield return null;
        }
        IEnumerator WaitForServing(Transform dish)
        {
            double deadline=Time.realtimeSinceStartupAsDouble+2.5;
            while(dish && !dish.gameObject.activeSelf && Time.realtimeSinceStartupAsDouble<deadline)yield return null;
            Need(dish && dish.gameObject.activeInHierarchy,"the cooked serving did not reach the counter");
        }

        void Kitchen()
        {
            game.Warp(game.World.Kitchen+Vector3.back*.91f);
            game.Player.rotation=Quaternion.identity;
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Kitchen,"kitchen proximity interaction");
        }
        float OutputPixels(RectTransform rect,float units)
        {
            var a=RectTransformUtility.WorldToScreenPoint(null,rect.TransformPoint(Vector3.zero));
            var b=RectTransformUtility.WorldToScreenPoint(null,rect.TransformPoint(Vector3.up*units));
            return Vector2.Distance(a,b);
        }
        float MeasureRecipeText(string mode)
        {
            var button=(RectTransform)NamedButton("烹饪萝卜清汤").transform;
            var line=Array.Find(button.parent.GetComponentsInChildren<Text>(),label=>label.text=="小萝卜");
            Need(line,"radish soup ingredient missing");
            float fontPx=OutputPixels(line.rectTransform,line.fontSize);
            float targetPx=OutputPixels(button,button.rect.height);
            float rasterPx=line.fontSize*line.pixelsPerUnit;
            Need(Mathf.Abs(rasterPx-fontPx)<.1f,"font atlas scale differs from displayed scale");
            Debug.Log(FormattableString.Invariant($"SPROUT_MENU_SCALE mode={mode} screen={Screen.width}x{Screen.height} nominalFontPixels={fontPx:F2} buttonPixels={targetPx:F2} rasterRequestPixels={rasterPx:F2}"));
            return fontPx;
        }
        void LegacyKitchenChecks()
        {
            string path=Path.Combine(Application.temporaryCachePath,"harbor-check",Guid.NewGuid().ToString("N"),"farm.json");
            Directory.CreateDirectory(Path.GetDirectoryName(path));
            // Version-one save shape before kitchens existed. Existing stock and plot must survive.
            File.WriteAllText(path,"{\"version\":1,\"day\":4,\"coins\":7,\"deliveryDay\":3,\"stock\":[{\"id\":\"radish\",\"produce\":2}],\"plots\":[{\"tilled\":true,\"wet\":true,\"crop\":\"radish\",\"nights\":1}]}");
            var oldFile=new FarmSave(path);
            var farm=oldFile.Read(game.State.crops);
            var soup=Array.Find(farm.recipes,r=>r.id=="radish_soup");
            var stew=Array.Find(farm.recipes,r=>r.id=="pumpkin_stew");
            Need(farm.day==4 && farm.coins==7 && farm.Open && farm.plots[0].wet && farm.DishCount(soup.id)==0,"legacy progress migration");
            Need(!farm.HasRowCan,"a save from before tool upgrades acquired a long-spout can");
            Need(farm.SprinklersInBag==0 && !farm.HasSprinkler(0),"old save gained a sprinkler at the origin");
            Need(!farm.Cook(stew,out _) && farm.Item("radish").produce==2,"missing second ingredient must preserve stock");
            var stack=Array.Find(farm.dishes,d=>d.id==soup.id);
            stack.count=FarmState.StackLimit;
            Need(!farm.Cook(soup,out _) && farm.Item("radish").produce==2,"full shelf must preserve stock");
            stack.count=0;
            Need(farm.Cook(soup,out _) && farm.Item("radish").produce==0,"cooking with migrated crops");
            oldFile.Write(farm);farm=oldFile.Read(game.State.crops);
            Need(farm.SellDish(soup,out _) && farm.coins==18 && farm.DishCount(soup.id)==0,"sell migrated serving by id");
            CheckSeedPurchaseLimits(farm,oldFile);
            Debug.Log("SPROUT_KITCHEN_LEGACY v1=true plot=true stock=true shortageAtomic=true fullStackAtomic=true reloadedSale=18");
        }
        IEnumerator Supper()
        {
            // Two radishes from the first planting remain in the garden.
            Kitchen();
            Need(!NamedButton("烹饪萝卜清汤").interactable,"recipe must show missing ingredients");
            game.Hud.Close();
            yield return BuySupperSeeds();
            int before=game.State.coins;
            for(int night=0;night<4;night++)
            {
                yield return WaterIfClear(0);
                if(night<2)foreach(int cell in new[]{1,2,4,6})yield return WaterIfClear(cell);
                yield return SleepAndCheckMorning();
            }
            foreach(int cell in new[]{0,1,2,4,5,6})yield return Work(cell,GardenTool.Pick);
            Need(game.State.Item("radish").produce==5 && game.State.Item("pumpkin").produce==1,"actual recipe harvest");
            Kitchen();
            if(Screen.width<=800)
            {
                game.Hud.FixedSheetScaleForStudy=true;game.Hud.Open(ScreenPanel.Kitchen);
                yield return Picture("Menu-Fixed");float oldFont=MeasureRecipeText("fixed");
                game.Hud.FixedSheetScaleForStudy=false;game.Hud.Open(ScreenPanel.Kitchen);
                yield return Picture("Menu-Responsive");float newFont=MeasureRecipeText("responsive");
                Need(newFont>=11.8f && newFont>=oldFont-.05f,"small viewport menu font target");
            }
            yield return Picture("08-RecipeBook");
            yield return ClickVisible("烹饪萝卜清汤");yield return ClickVisible("烹饪萝卜清汤");
            Need(!NamedButton("烹饪萝卜清汤").interactable,"shortage after consecutive servings");
            yield return ClickVisible("烹饪南瓜田园煲");
            Need(game.State.DishCount("radish_soup")==2 && game.State.DishCount("pumpkin_stew")==1
                && game.State.Item("radish").produce==0 && game.State.Item("pumpkin").produce==0,"all recipe yields and cost");
            game.Hud.Close();
            yield return WaitForServing(game.World.Serving);
            game.Warp(game.World.Kitchen+new Vector3(-1.17f,0,-.66f));
            game.Player.rotation=Quaternion.LookRotation(game.World.Kitchen-game.Player.position);
            yield return Picture("09-Stove");
            game.Reload();
            Need(game.State.DishCount("radish_soup")==2 && game.State.DishCount("pumpkin_stew")==1,"cooked dishes lost on reload");
            Trade();
            yield return ScrollIntoView("出售南瓜田园煲");
            yield return Picture("10-MarketDishes");
            yield return ClickVisible("出售萝卜清汤");yield return ClickVisible("出售萝卜清汤");
            Need(!NamedButton("出售萝卜清汤"),"empty shelf still lists a sale");
            yield return ClickVisible("出售南瓜田园煲");
            game.Hud.Close();game.Reload();
            Need(game.State.coins==before+47 && game.State.DishCount("radish_soup")==0 && game.State.DishCount("pumpkin_stew")==0,"sales persisted once");
            Debug.Log($"SPROUT_KITCHEN radishes=5 pumpkins=1 soup=2 stew=1 before={before} after={game.State.coins} save=true uGuiPointer=true screen={Screen.width}x{Screen.height}");
        }
        IEnumerator CheckDawn()
        {
            var farm=game.State;
            Need(game.IsMarketSlice && farm.day==28 && farm.RainTomorrow,"expected the last spring morning");
            var radish=farm.Definition("radish");
            farm.Item("radish").seeds=2;
            Need(farm.Tend(0,GardenTool.Seed,radish,out _) && farm.Tend(1,GardenTool.Seed,radish,out _)
                && farm.Tend(0,GardenTool.Water,radish,out _),"could not prepare one wet and one dry seed bed");
            farm.Item("radish").produce=1;
            Need(farm.Ship("radish"),"could not put a radish in the shipping box");
            int wallet=farm.coins;
            game.World.Refresh(farm);
            game.Warp(game.World.Door+Vector3.back*.36f);
            game.Save();
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Home,"home interaction");
            var dry = GameObject.Find("Dry beds tonight");
            Need(dry && dry.GetComponent<Text>().text == "4 畦待浇",
                "forecast counted empty, ripe or already wet plots");
            yield return Picture("Dawn-Forecast");

            Press("休息到明天");
            Need(game.Resting && farm.day == 28 && farm.coins == wallet, "the farm advanced on the click");
            game.Reload();
            farm = game.State;
            Need(!game.Resting && farm.day == 28 && farm.coins == wallet && farm.shipping.Value == radish.sell,
                "reloading before settlement spent a night");

            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home, "could not reopen the forecast");
            var rest = NamedButton("休息到明天");
            rest.onClick.Invoke();
            rest.onClick.Invoke();
            var curtain = GameObject.Find("Night curtain");
            var opacity = curtain.GetComponent<CanvasGroup>();
            Need(game.Resting && farm.day == 28 && opacity.alpha == 0f, "rest re-entered before the fade");
            Canvas.ForceUpdateCanvases();
            var restRect = (RectTransform)rest.transform;
            var pointer = new PointerEventData(EventSystem.current)
            {
                position = RectTransformUtility.WorldToScreenPoint(null, restRect.TransformPoint(restRect.rect.center))
            };
            var hits = new List<RaycastResult>();
            EventSystem.current.RaycastAll(pointer, hits);
            Need(!rest.IsInteractable() && hits.Count == 0, "the night transition accepted a second click or submit");

            var beforeMove = game.Player.position;
            game.RouteInput = Vector2.right;
            yield return rendered;
            game.RouteInput = null;
            Need(beforeMove == game.Player.position, "the farmer walked during the transition");

            double deadline = Time.realtimeSinceStartupAsDouble + 3;
            while (farm.day == 28 && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            var title = GameObject.Find("Dawn date");
            var weather = GameObject.Find("Dawn weather");
            Need(farm.day == 29 && opacity.alpha == 1f && title && title.GetComponent<Text>().text == "夏日 01"
                && weather && weather.GetComponent<Text>().text == "夏雨",
                "summer was not settled behind the full cover");
            yield return Picture("Dawn-Title", scenery: false);

            yield return FinishRest();
            Need(!curtain.activeInHierarchy && farm.day == 29 && game.World.RainVisible && farm.plots[0].nights == 1
                && farm.plots[1].nights == 0 && farm.plots[1].wet && farm.coins == wallet + radish.sell
                && farm.shipping.Value == 0,"the morning did not settle each plot and the shipment exactly once");
            yield return Picture("Dawn-Open");

            game.Reload();
            farm = game.State;
            Need(farm.day == 29 && farm.coins == wallet + radish.sell && farm.shipping.Value == 0
                && farm.plots[0].nights == 1 && farm.plots[1].nights == 0 && farm.plots[1].wet,
                "reloading repeated the growth or payout");
            Need(game.Interact() && game.Hud.Panel == ScreenPanel.Home && !GameObject.Find("Dry beds tonight"),
                "a rainy morning still warned about dry beds");
            Press("休息到明天");
            yield return FinishRest();
            Need(farm.day == 30 && farm.plots[1].nights == 1 && farm.coins == wallet + radish.sell,
                "the second night did not apply the rain's water");
            Debug.Log($"SPROUT_DAWN_TRANSITION spring=28 covered=29 dawn=30 dryBeds=4 growthAtDawn=1,0 rainGrowth=1 paid={farm.coins-wallet} duplicate=false reload=before,after screen={Screen.width}x{Screen.height}");
        }

        IEnumerator FinishRest()
        {
            double deadline = Time.realtimeSinceStartupAsDouble + 3;
            while (game.Resting && Time.realtimeSinceStartupAsDouble < deadline) yield return null;
            Need(!game.Resting, "the night transition did not release input");
        }

        IEnumerator SleepAndCheckMorning()
        {
            bool forecast=game.State.RainTomorrow;
            game.Warp(game.World.Door+Vector3.back*.36f);
            Need(game.Interact()&&game.Hud.Panel==ScreenPanel.Home,"home interaction");
            var forecastTitle=GameObject.Find("Forecast title").GetComponent<Text>();
            Need(forecastTitle.text=="明日"+FarmCalendar.Tomorrow(game.State.day).WeatherLabel,"forecast was not shown before bed");
            Press("休息到明天");
            yield return FinishRest();
            var today=GameObject.Find("Today weather").GetComponent<Text>();
            var icon=GameObject.Find("Today weather icon").GetComponent<Image>().sprite;
            Need(game.State.IsRainy==forecast && today.text==FarmCalendar.On(game.State.day).WeatherLabel
                && icon && icon.texture.name==(forecast?"rain":"sun"),"forecast disagrees with weather on waking");
        }
        void Trade()
        {
            game.Warp(game.World.Shop+new Vector3(.1f,0,-.41f));Need(game.Interact()&&game.Hud.Panel==ScreenPanel.Market,"market interaction");
        }
        IEnumerator Picture(string name, bool scenery = true)
        {
            for(int i=0;i<6;i++)yield return rendered;
            if(!CaptureRequested(name))yield break;
            yield return null;
            yield return rendered;
            WritePlayerPicture(name, scenery);
        }
        void WritePlayerPicture(string name, bool scenery = true)
        {
            var tex=ScreenCapture.CaptureScreenshotAsTexture();
            Need(tex, "completed player frame unavailable");
            try { SavePlayerPicture(name, tex, scenery); }
            finally { Destroy(tex); }
        }
        void SavePlayerPicture(string name, Texture2D tex, bool scenery)
        {
            Directory.CreateDirectory(shots);
            var data=tex.GetPixels32();
            int magenta=0, count=0, varied=0, bright=0;
            for(int i=0;i<data.Length;i+=53)
            {
                var pixel=data[i];
                count++;
                if(pixel.r>205 && pixel.b>205 && pixel.g<65) magenta++;
                if(Mathf.Max(pixel.r,pixel.g,pixel.b)-Mathf.Min(pixel.r,pixel.g,pixel.b)>32) varied++;
                if(pixel.r>200 && pixel.g>180 && pixel.b>140) bright++;
            }
            File.WriteAllBytes(Path.Combine(shots,name+".jpg"),tex.EncodeToJPG(93));
            Debug.Log($"SPROUT_STILL {name} size={Screen.width}x{Screen.height} chromatic={varied}/{count} magenta={magenta}");
            bool readable = scenery ? varied>count/12 : bright>count/1000 && bright<count/20;
            Need(magenta<count/200 && readable,"missing color, title contrast or shader in actual frame");
        }
        IEnumerator Gather(string id, bool reloadOnRelease = false)
        {
            var trunk=game.World.FruitTreeTransform(id);
            game.Warp(trunk.position+new Vector3(.78f,0,-.75f));
            var rest=trunk.localRotation;
            int before=game.State.Remaining(id), held=game.State.Item("mandarin").produce;
            int taken=Math.Min(before,FarmState.StackLimit-held);
            Need(game.Interact() && game.Working,"tree interaction missing "+id);
            var view=game.GatherBasket;
            Need(view.Visible && view.Count==0 && !game.Interact() && game.State.Remaining(id)==before,
                "fruit left before the player lifted the basket");
            bool seen=false, landed=false;
            float releaseError=0;
            int limit=0;
            while(game.Working && ++limit<180)
            {
                yield return null;
                if(view.Count==0)continue;
                Need(view.Count==taken && game.State.Remaining(id)==before-taken &&
                    game.State.Item("mandarin").produce==held+taken,
                    "loose fruit count disagrees with the accepted harvest");
                seen=true;
                landed|=view.Landed==taken;
                releaseError=view.DepartureGap;
                if(reloadOnRelease)
                {
                    game.Reload();
                    break;
                }
            }
            Need(seen && (landed || reloadOnRelease) && releaseError<.018f && !game.Working &&
                game.State.Item("mandarin").produce==held+taken && game.State.Remaining(id)==before-taken,
                "harvest batch failed to leave the stem, land, or survive reload");
            Need(!view.Visible && view.Count==0 && Quaternion.Angle(rest,trunk.localRotation)<.01f,
                "finished gather left the basket, fruit, or branch animation active");
            Debug.Log(FormattableString.Invariant($"SPROUT_GATHER_TRANSFER tree={id} picked={taken} remaining={before-taken} originGapM={releaseError:F4} landed={landed} reload={reloadOnRelease} screen={Screen.width}x{Screen.height}"));
        }

        IEnumerator OrchardFraming()
        {
            var eye=game.World.View;
            game.World.Zoom(100);
            foreach(var tree in game.State.trees)
            {
                var trunk=new Vector3(tree.x,0,tree.z);
                Vector3 side=tree.z < -7 ? Vector3.forward : Vector3.back;
                game.Warp(trunk+Vector3.right*.72f+side*.85f);
                Vector3 farmer=game.Player.position+Vector3.up*.9f;
                Vector3 fruit=trunk+Vector3.up*(tree.size*1.8f);
                var current=eye.transform.position;
                var previousFocus=new Vector3(Mathf.Clamp(game.Player.position.x*.49f,-2.8f,3f),.74f,Mathf.Clamp(game.Player.position.z*.42f+1.38f,-1.4f,2.6f));
                eye.transform.position=previousFocus+new Vector3(6.4f,12.5f,-15);
                var oldFarmer=eye.WorldToViewportPoint(farmer);var oldFruit=eye.WorldToViewportPoint(fruit);
                eye.transform.position=current;
                var nowFarmer=eye.WorldToViewportPoint(farmer);var nowFruit=eye.WorldToViewportPoint(fruit);
                bool InFrame(Vector3 v)=>v.z>0 && v.x>=.149f && v.x<=.851f && v.y>=.169f && v.y<=.831f;
                Need(InFrame(nowFarmer)&&InFrame(nowFruit),$"closest zoom clips {tree.id}: farmer={nowFarmer} fork={nowFruit}");
                if(tree.id=="west-lawn" && (CaptureRequested("OrchardCamera-Previous") || CaptureRequested("OrchardCamera-Current")))
                {
                    bool enabledBefore=game.enabled;
                    float speed=Time.timeScale;
                    int crown=Shader.PropertyToID("_HarborCrownClock"),water=Shader.PropertyToID("_HarborStudyClock");
                    float oldCrown=Shader.GetGlobalFloat(crown),oldWater=Shader.GetGlobalFloat(water);
                    game.enabled=false;Time.timeScale=0;
                    Shader.SetGlobalFloat(crown,2.25f);Shader.SetGlobalFloat(water,2.25f);
                    try
                    {
                        eye.transform.position=previousFocus+new Vector3(6.4f,12.5f,-15);
                        yield return Picture("OrchardCamera-Previous");
                        eye.transform.position=current;
                        yield return Picture("OrchardCamera-Current");
                    }
                    finally
                    {
                        eye.transform.position=current;
                        Shader.SetGlobalFloat(crown,oldCrown);Shader.SetGlobalFloat(water,oldWater);
                        Time.timeScale=speed;game.enabled=enabledBefore;
                    }
                }
                Debug.Log(FormattableString.Invariant($"SPROUT_FRAMING tree={tree.id} oldFarmer={oldFarmer.x:F3},{oldFarmer.y:F3} oldFruit={oldFruit.x:F3},{oldFruit.y:F3} newFarmer={nowFarmer.x:F3},{nowFarmer.y:F3} newFruit={nowFruit.x:F3},{nowFruit.y:F3} zoom={eye.orthographicSize:F1}"));
            }
        }
        IEnumerator OrchardTrip()
        {
            const string west="west-path", south="south-bank";
            var farm=game.State;
            var fruit=farm.Definition("mandarin");
            int wallet=farm.coins;
            yield return OrchardFraming();
            game.World.SetZoom(HarborWorld.DefaultZoom);
            game.Warp(new Vector3(1.10f,0,-7.50f));
            yield return null;
            var actionBar=FieldWidget("Action prompt");
            Need(actionBar.gameObject.activeInHierarchy && actionBar.GetComponentInChildren<Text>().text.Contains("蜜橘"),"no contextual action beside ripe tree");
            var eye=game.World.View;
            for(int slot=0;slot<game.World.Orchard.FruitSlots;slot++)
            {
                var pixel=eye.WorldToScreenPoint(game.World.Orchard.FruitPosition(south,slot));
                Need(pixel.z>0 && !RectTransformUtility.RectangleContainsScreenPoint(actionBar,pixel),"action hint hides south-bank fruit "+slot);
            }
            yield return Picture("OrchardCamera-SouthHUD");
            Debug.Log($"SPROUT_ORCHARD_HUD tree=south-bank clearSlots={game.World.Orchard.FruitSlots} zoom={eye.orthographicSize:F2}");
            Need(farm.Remaining(west)==3 && farm.Remaining(south)==3 && farm.Item(fruit.id).produce==0,"initial fruit");
            var westMesh=game.World.Orchard.RendererFor(west).GetComponent<MeshFilter>();
            var southMesh=game.World.Orchard.RendererFor(south).GetComponent<MeshFilter>();
            var fullMesh=westMesh.sharedMesh;
            Need(fullMesh==southMesh.sharedMesh && game.World.FruitTreeTransform(west).GetComponentsInChildren<MeshRenderer>().Length==1,"full orchard trees must share one cached mesh");
            var previousSeed=game.Seed;
            game.EquipSeed(fruit);
            Need(game.Seed==previousSeed && !farm.Buy(fruit),"fruit exposed as seeds");
            game.Warp(new Vector3(-6.3f,0,-3.8f));
            Need(!game.Interact()&&!game.Working&&farm.Remaining(west)==3,"picked from a distance");
            game.Warp(game.World.FruitTreeTransform(west).position+new Vector3(.78f,0,-.75f));
            yield return Picture("11-RipeOrchard");
            game.Save();
            Need(game.Interact() && game.GatherBasket.Visible,"could not start the reload trial");
            game.Reload();
            farm=game.State;
            Need(!game.Working && !game.GatherBasket.Visible && farm.Remaining(west)==3 &&
                farm.Item(fruit.id).produce==0,"reload before fruit release did not cancel the action");
            Debug.Log("SPROUT_GATHER_RELOAD_BEFORE picked=0 branch=3 viewCleared=true");
            yield return Gather(west);
            Need(!game.Interact() && farm.Remaining(south)==3,"empty tree or adjacent tree changed");
            yield return Picture("12-PickedOrchard");
            game.Reload();farm=game.State;
            Need(farm.NightsUntilRipe(west)==3 && farm.Remaining(west)==0 && farm.Item(fruit.id).produce==3,"same-day orchard reload");
            Kitchen();yield return ClickVisible("烹饪蜜橘果酱");
            Need(game.World.Serving.name=="MandarinJamJar" && farm.DishCount("mandarin_jam")==1 && farm.Item(fruit.id).produce==1,"actual jam recipe and jar");
            game.Hud.Close();
            game.Warp(game.World.Kitchen+new Vector3(-1.17f,0,-.66f));
            game.Player.rotation=Quaternion.LookRotation(game.World.Kitchen-game.Player.position);
            yield return Picture("13-MandarinJam");
            yield return JarPortrait("31-MandarinJamJar");
            Trade();yield return ClickVisible("出售蜜橘果酱");game.Hud.Close();
            game.Warp(game.World.Shipping+Vector3.back*.76f);
            Need(game.Interact()&&game.Hud.Panel==ScreenPanel.Shipping,"send remaining orange through the shipping UI");
            yield return ClickVisible("放入蜜橘");game.Hud.Close();
            Need(farm.shipping.Value==5 && farm.coins==wallet+13,"jam payment and stored fruit");
            for(int nights=1;nights<=3;nights++)
            {
                yield return SleepAndCheckMorning();game.Reload();farm=game.State;
                Need(farm.NightsUntilRipe(west)==3-nights && farm.Remaining(west)==(nights==3?3:0),"regrow on the third dawn only");
                Need(farm.coins==wallet+18 && farm.Remaining(south)==3,"payout or tree independence on reload");
            }
            Need(westMesh.sharedMesh==fullMesh,"regrown tree must reuse its original full mesh");
            int ordinaryWallet=farm.coins;
            yield return MarketOrderTrip();
            farm=game.State;
            int boundaryWallet=farm.coins;
            // Seed only the capacity boundary; the actual pick, sale, sleep and reload use player entry points.
            farm.Item(fruit.id).produce=98;game.Save();
            yield return Gather(south,reloadOnRelease:true);
            farm=game.State;
            Need(farm.Remaining(south)==2 && farm.Item(fruit.id).produce==99 && !game.Interact(),"partial basket and full-basket retry");
            game.Reload();yield return SleepAndCheckMorning();game.Reload();farm=game.State;
            Need(farm.TodayOrder.id=="garden_basket" && !farm.IsOrderTracked,"the opening order was tracked again on its next rotation");
            yield return ClickVisible("竹篮");
            Need(!GameObject.Find("随身采购笺"),"expired order slip returned on the next matching date");
            yield return ClickVisible("Close");
            Debug.Log("SPROUT_ORDER_ROTATION opening=garden_basket nextMatch=garden_basket staleSlip=false");
            Need(farm.Remaining(south)==2 && farm.NightsUntilRipe(south)==0,"partly picked tree must retain its remaining fruit across dawn");
            Trade();Press("卖出一个蜜橘");game.Hud.Close();
            yield return Gather(south);
            Need(farm.Remaining(south)==1 && farm.Item(fruit.id).produce==99 && farm.coins==boundaryWallet+5,"partial pick after making room");
            Debug.Log($"SPROUT_ORCHARD gathered=3 jamPaid=13 shippedPaid=5 nights=3 partial=2,1 fullStops=true initialWallet={wallet} afterOrdinaryTrip={ordinaryWallet} sharedMesh=true save=true");
        }
        void AtOrderBoard()
        {
            game.Warp(game.World.OrderBoardPosition+Vector3.back*.70f);
            Need(game.Interact()&&game.Hud.Panel==ScreenPanel.Orders,"market order board unreachable");
        }

        static void CheckBreakfastSlip(int missingRadishes,int missingJam,string expectedPrep)
        {
            var slip=GameObject.Find("随身采购笺");
            Need(slip,"tracked breakfast is missing from the basket");
            var labels=slip.GetComponentsInChildren<Text>();
            Text Label(string name) => Array.Find(labels,label=>label.name==name);
            string Balance(int n) => n==0?"已备齐":$"还差 {n}";
            Need(Array.Exists(labels,label=>label.text=="河湾早餐") && Label("采购报酬")?.text=="报酬 28 枚","wrong basket order or reward");
            Need(Label("所缺-radish")?.text==Balance(missingRadishes) && Label("所缺-mandarin_jam")?.text==Balance(missingJam),"basket shortages do not match harvested and cooked items");
            Need(Label("采购备料")?.text==expectedPrep,"incorrect ingredient advice, expected: "+expectedPrep);
        }

        IEnumerator MarketOrderTrip()
        {
            const string jam="mandarin_jam", radish="radish";
            var farm=game.State;
            Need(farm.TodayOrder.id=="garden_basket" && game.World.OrderBoard.gameObject.activeInHierarchy,"opening order rotation");
            yield return PropDetailPicture("81-OrderBoardWood", game.World.OrderBoardPosition, .70f, .94f);
            AtOrderBoard();
            int start=farm.coins;
            game.DeliverOrder();
            var display=game.World.Receiving;
            Need(!farm.OrderDone && farm.coins==start && !NamedButton("交付今日订单").interactable,"empty delivery charged or paid");
            Need(display.Table.gameObject.activeInHierarchy && display.Count==0 && !display.IsHandoffPlaying,
                "the rejected delivery left goods or played a handoff");
            yield return ClickVisible("记下采购笺");
            Need(farm.IsOrderTracked && NamedButton("取消记录"),"order page did not switch into tracked state");
            yield return ClickVisible("Close");
            game.Reload();farm=game.State;
            Need(farm.IsOrderTracked,"same-day order pin was not saved");
            game.Warp(HarborWorld.Center(1)+Vector3.back*.65f);
            yield return ClickVisible("竹篮");
            Need(GameObject.Find("随身采购笺"),"pinned order did not reach the field basket");
            yield return ClickVisible("取消记录");
            Need(game.Hud.Panel==ScreenPanel.Bag && !GameObject.Find("随身采购笺") && !farm.IsOrderTracked,"removing the slip failed");
            yield return ClickVisible("Close");
            game.Reload();farm=game.State;
            Need(!farm.IsOrderTracked,"cancelled slip came back from disk");
            AtOrderBoard();yield return ClickVisible("记下采购笺");yield return ClickVisible("Close");
            Trade();Press("购买小萝卜种");Press("购买小萝卜种");game.Hud.Close();
            game.Hud.Open(ScreenPanel.Bag);Press("选用小萝卜种");
            foreach(int cell in new[]{1,2})yield return Work(cell,GardenTool.Seed);
            for(int night=0;night<2;night++)
            {
                foreach(int cell in new[]{1,2})yield return WaterIfClear(cell);
                yield return SleepAndCheckMorning();
            }
            Need(farm.TodayOrder.id=="breakfast" && farm.TomorrowOrder.id=="picnic","daily order rollover or preview");
            Need(!farm.IsOrderTracked,"incomplete slip survived bedtime");
            AtOrderBoard();yield return ClickVisible("记下采购笺");yield return ClickVisible("Close");
            game.Reload();farm=game.State;
            var field=(HarborWorld.Center(1)+HarborWorld.Center(2))*.5f+Vector3.back*.65f;
            game.Warp(field);
            yield return ClickVisible("竹篮");
            CheckBreakfastSlip(2,1,"备料还差　蜜橘 ×2");
            yield return Picture("27-OrderIngredients");
            yield return ClickVisible("Close");
            yield return Gather("west-lawn");
            yield return ClickVisible("竹篮");
            CheckBreakfastSlip(2,1,"可去灶台做蜜橘果酱");
            yield return ClickVisible("Close");
            Kitchen();yield return ClickVisible("烹饪蜜橘果酱");game.Hud.Close();
            game.Warp(field);
            var stand=game.Player.position;
            var board=game.World.OrderBoardPosition;
            float boardDistance=Vector2.Distance(new Vector2(stand.x,stand.z),new Vector2(board.x,board.z));
            Need(boardDistance>4 && game.Reachable(1) && game.Reachable(2),"comparison spot must reach both crops and be away from the order board");
            int reads=0;
            float maxDisplacement=0;
            foreach(int cell in new[]{1,2})
            {
                yield return Work(cell,GardenTool.Pick,false);
                yield return ClickVisible("竹篮");
                CheckBreakfastSlip(2-cell,0,null);
                reads++;
                var moved=game.Player.position-stand;
                maxDisplacement=Mathf.Max(maxDisplacement,new Vector2(moved.x,moved.z).magnitude);
                if(cell==2)
                {
                    int wallet=farm.coins;
                    game.DeliverOrder();
                    Need(!NamedButton("交付今日订单") && !farm.OrderDone && farm.coins==wallet && farm.CanFillOrder,"the field basket allowed remote delivery");
                }
                yield return Picture(cell==1?"25-OrderBasketMissing":"26-OrderBasketReady");
                yield return ClickVisible("Close");
            }
            Need(maxDisplacement<.01f && reads==2,"basket checks displaced the player from the field");
            Debug.Log(FormattableString.Invariant($"SPROUT_ORDER_WATCH saved=true cancelled=true prep=2,0,cooked fieldReads={reads} boardDistance={boardDistance:F2} displacement={maxDisplacement:F3} screen={Screen.width}x{Screen.height}"));
            OrderPreparationStudy.Check(farm.crops);
            OrderPreparationStudy.CheckDueDate(farm.crops);
            game.Reload();farm=game.State;
            Trade();yield return ClickVisible("今日订单");
            Need(farm.CanFillOrder && NamedButton("交付今日订单").interactable,"fresh crops and jam must fill order");
            int before=farm.coins;
            yield return Picture("15-MarketOrder");
            int tomorrowDay=farm.day+1;
            string nextId=farm.TomorrowOrder.id;
            var oldCancel=NamedButton("取消记录").onClick;
            yield return ClickVisible("记下明日订单");
            oldCancel.Invoke();
            Need(farm.IsTrackingOrderOn(tomorrowDay) && farm.TrackedOrder.id==nextId &&
                NamedButton("取消明日记录") && farm.CanFillOrder,
                "an old sheet removed the next order, or recording it prevented today's delivery");
            bool stoveHadPreview=game.World.Serving.gameObject.activeInHierarchy;
            yield return ClickVisible("交付今日订单");
            Need(!game.World.Serving.gameObject.activeInHierarchy,"the spent jam still appeared on the kitchen counter");
            Need(farm.OrderDone && farm.coins==before+28 && farm.Item(radish).produce==0 && farm.DishCount(jam)==0,"order settlement");
            Need(GameObject.Find("订单款项").GetComponent<Text>().text=="已收 28 枚","receipt did not show the paid amount");
            Need(display.Count==3 && display.IsHandoffPlaying,"the paid order did not begin the handoff");
            while(display.IsHandoffPlaying && !display.AtCatch)yield return null;
            Need(display.AtCatch && display.PoseGap<.032f && display.IdleGap>.18f,
                "Aru did not reach the parcel at the corner for the breakfast order");
            var elbow=display.CheckElbowAtCatch();
            Debug.Log(FormattableString.Invariant($"SPROUT_ARU_CONTACT idleGapM={display.IdleGap:F3} posedGapM={display.PoseGap:F3} plainElbowInside={elbow.plainInside} posedElbowInside={elbow.posedInside} screen={Screen.width}x{Screen.height}"));
            Need(!elbow.posedInside,"Aru's elbow clipped through the receiving table");
            yield return Picture("28-OrderPaid");
            game.DeliverOrder();
            Need(farm.IsTrackingOrderOn(tomorrowDay) && !NamedButton("记下采购笺"),
                "today's sale erased tomorrow's note or left today's pin action available");
            game.Hud.Close();game.Reload();farm=game.State;
            Need(!display.IsHandoffPlaying && display.CountOf(jam)==1 && display.CountOf(radish)==2,
                "the reload replayed the handoff or did not restore its actual contents");
            var deliveredRoot=farm.DeliveredOrderToday.needs[1];
            var scheduledRoot=farm.TodayOrder.needs[1];
            int oldCount=scheduledRoot.count;
            scheduledRoot.count=8;
            try
            {
                Need(deliveredRoot.id==radish && deliveredRoot.count==2 && display.Count==3,
                    "the delivered quantities changed with the rotating catalog");
            }
            finally { scheduledRoot.count=oldCount; }
            yield return ClickVisible("竹篮");
            Need(farm.IsTrackingOrderOn(tomorrowDay) && farm.TrackedOrder.id==nextId &&
                GameObject.Find("采购日期")?.GetComponent<Text>().text=="明日采购笺",
                "the basket did not restore the next day's note after today's sale");
            yield return ClickVisible("Close");
            AtOrderBoard();game.DeliverOrder();
            Need(farm.OrderPaymentToday==28 && GameObject.Find("订单款项").GetComponent<Text>().text=="已收 28 枚","paid receipt did not survive reload");
            Need(farm.OrderDone && farm.coins==before+28 && !NamedButton("交付今日订单").interactable,"duplicate sale after reload");
            game.Hud.Close();yield return SleepAndCheckMorning();game.Reload();
            farm=game.State;
            Need(!farm.OrderDone && farm.TodayOrder.id==nextId && farm.coins==before+28 &&
                farm.IsTrackingOrderOn(farm.day),"the recorded order did not become the active order after sleep");
            yield return ClickVisible("竹篮");
            Need(GameObject.Find("采购日期")?.GetComponent<Text>().text=="今日采购笺",
                "the basket still presented the current order as tomorrow's");
            yield return ClickVisible("Close");
            Debug.Log($"SPROUT_ORDER_FUTURE active={nextId} staleButton=false saved=true afterDelivery=true promoted=true screen={Screen.width}x{Screen.height}");
            Need(display.Table.gameObject.activeInHierarchy && display.Count==0 && !display.IsHandoffPlaying,
                "yesterday's goods remained on the table");
            var legacy=JsonUtility.FromJson<FarmState>(
                "{\"day\":8,\"deliveryDay\":7,\"lastMarketOrderDay\":8,\"lastOrderPayment\":18}");
            legacy.Bind(farm.crops);
            Need(legacy.OrderDone && legacy.OrderPaymentToday==18 && legacy.DeliveredOrderToday.id=="garden_basket"
                && legacy.DeliveredOrderToday.needs.Length==2,"an old paid save lost its receipt");
            Debug.Log($"SPROUT_MARKET_RECEIVING rejected=0 paid=3 reloadJam=1 reloadRadish=2 replay=false dawn=0 catalogChangeSafe=true legacy=true stoveBefore={stoveHadPreview} stoveAfter=false");
            Debug.Log($"SPROUT_MARKET_ORDER recipe=breakfast jam=1 radishes=2 seedCost=6 normalValue=21 reward=28 before={before} after={game.State.coins} repeatBlocked=true next=picnic");
        }
        static RectTransform FieldWidget(string name)
        {
            var widget=GameObject.Find("Harbor HUD").transform.Find("Field HUD/"+name);
            Need(widget,"field widget missing: "+name);
            return (RectTransform)widget;
        }

        IEnumerator CheckFieldUI()
        {
            game.Warp(new Vector3(-7,0,-2.8f));
            yield return rendered;
            yield return rendered;
            Need(!FieldWidget("Action prompt").gameObject.activeInHierarchy,"a standing instruction remains during free exploration");
            Need(game.State.Open && !FieldWidget("Market note").gameObject.activeInHierarchy,"the completed market request stayed pinned");

            var calendar=FieldWidget("Calendar");
            var pointer=new PointerEventData(EventSystem.current){
                position=RectTransformUtility.WorldToScreenPoint(null,calendar.TransformPoint(calendar.rect.center))
            };
            var hits=new List<RaycastResult>();
            EventSystem.current.RaycastAll(pointer,hits);
            Need(!hits.Exists(hit=>hit.module is GraphicRaycaster),"the read-only calendar captures the player's pointer");
            yield return ClickVisible("竹篮");
            Need(game.Hud.Panel==ScreenPanel.Bag,"bag control did not open the inventory");
            yield return ClickVisible("Close");
            yield return ClickVisible("Controls");
            Need(game.Hud.Panel==ScreenPanel.Controls,"controls button did not open help");
            var keys=Array.Find(FindObjectsByType<Text>(FindObjectsSortMode.None),label=>label.text.Contains("WASD"));
            Need(keys,"movement keys missing from on-demand help");
            yield return ClickVisible("Close");
            Need(game.Hud.Panel==ScreenPanel.None,"closing the controls failed");
            Debug.Log($"SPROUT_FIELD_UI idlePrompt=false completedNote=false calendarPassThrough=true bagClick=true helpClick=true emptySeedBlocked=true screen={Screen.width}x{Screen.height}");
        }

        IEnumerator ChooseLook()
        {
            game.Warp(new Vector3(-.55f,0,-2.78f));
            int mode=game.World.Orchard.Mode;
            int wallet=game.State.coins;
            yield return ClickVisible("画风");
            Need(game.Hud.Panel==ScreenPanel.SceneLooks,"style selector unavailable");
            var looks=HarborSceneLooks.All;
            Need(looks.Count>1 && looks[0].id=="storybook","default look missing");
            HarborLighting.Apply(false);
            for(int step=1;step<=looks.Count;step++)
            {
                var chosen=looks[step%looks.Count];
                yield return ClickVisible("画风-"+chosen.id);
                Need(HarborLighting.Stylized && HarborSceneLooks.Current.id==chosen.id,"menu selection failed for "+chosen.id);
                foreach(var profile in looks)
                {
                    var labels=NamedButton("画风-"+profile.id).GetComponentsInChildren<Text>();
                    Need(Array.Exists(labels,label=>label.text==profile.label),"style name missing: "+profile.id);
                    bool selected=profile.id==chosen.id;
                    Need(labels.Length==(selected?2:1) && Array.Exists(labels,label=>label.text=="已选")==selected,
                        "style row must show its name and mark only the current choice: "+profile.id);
                }
                if(chosen.id=="endfield")yield return Picture("14-LookMenu");
                if(chosen.id=="wuthering" && CaptureRequested("24-WutheringLookMenu"))yield return Picture("24-WutheringLookMenu");
            }
            bool fade=game.World.Foreground.Enabled;
            yield return ClickVisible("前景淡出");
            Need(game.World.Foreground.Enabled!=fade && HarborSceneLooks.Current.id==looks[0].id,
                "foreground setting changed the selected look or did not toggle");
            yield return ClickVisible("前景淡出");
            Need(game.World.Foreground.Enabled==fade && game.World.Orchard.Mode==mode && game.State.coins==wallet,
                "render controls changed orchard or economy");
            yield return ClickVisible("Close");
            Need(game.Hud.Panel==ScreenPanel.None && HarborSceneLooks.Current.id==looks[0].id,"return from style preview");
            for(int step=1;step<=looks.Count;step++)
            {
                game.CycleSceneLook();
                Need(HarborSceneLooks.Current.id==looks[step%looks.Count].id,"F4 cycle order at step "+step);
            }
            Debug.Log($"SPROUT_LOOK_UI checked={looks.Count} f2Restored=true orchardIndependent=true screen={Screen.width}x{Screen.height}");
        }
        IEnumerator WeatherPicture(string name)
        {
            if(!CaptureRequested(name))yield break;
            game.Warp(new Vector3(-.55f,0,-2.78f));
            game.Player.rotation=Quaternion.Euler(0,157,0);
            game.SelectTool(GardenTool.Hoe);
            yield return new WaitForSecondsRealtime(1.95f);
            yield return Picture(name);
        }

        IEnumerator RainyPlanting()
        {
            const int drySeed=3, rainSeed=7;
            const string radish="radish";
            for(int i=0;i<28 && (game.State.IsRainy || !game.State.RainTomorrow);i++)yield return SleepAndCheckMorning();
            Need(!game.State.IsRainy && game.State.RainTomorrow && !game.World.RainVisible,"sunny day ahead of a shower");
            const string returnLook="storybook";
            Need(game.SelectSceneLook(returnLook,false),"missing the clear weather reference look");
            var sun=RenderSettings.sun;
            var clearDirection=sun.transform.forward;
            float clearIntensity=sun.intensity, clearShadow=sun.shadowStrength;
            Trade();Press("购买小萝卜种");Press("购买小萝卜种");game.Hud.Close();
            game.Hud.Open(ScreenPanel.Bag);Press("选用小萝卜种");
            var center=HarborWorld.Center(drySeed);
            game.Warp(center+Vector3.back*3f);
            Need(!game.Reachable(drySeed),"weather walk must start outside plot reach");
            var cam=game.World.View.transform;
            var right=Vector3.ProjectOnPlane(cam.right,Vector3.up).normalized;
            var forward=Vector3.ProjectOnPlane(cam.forward,Vector3.up).normalized;
            var towardField=new Vector2(right.z,forward.z);
            for(int i=0;i<50 && !game.Reachable(drySeed);i++){game.Step(towardField,false,1f/30);yield return null;}
            Need(game.Reachable(drySeed),"could not walk to the planting bed");
            yield return Work(drySeed,GardenTool.Hoe,false);
            yield return Work(drySeed,GardenTool.Seed,false);
            Need(game.State.plots[drySeed].crop==radish && !game.State.plots[drySeed].wet && !game.State.plots[rainSeed].tilled,
                "dry bed and untouched grass required for weather comparison");
            yield return WeatherPicture("16-SpringClear");
            yield return SleepAndCheckMorning();
            Need(game.State.IsRainy && !game.State.RainTomorrow && game.World.RainVisible && game.World.RainStreakCount>0,
                "missing rain geometry or rain did not arrive");
            Need(game.World.AruRainHat.gameObject.activeInHierarchy && game.World.AruRainHat.IsChildOf(game.World.Aru),"rain hat must follow Aru");
            var oldBed=game.State.plots[drySeed];
            Need(oldBed.wet && oldBed.nights==0 && !game.State.plots[rainSeed].wet,"rain retroactively grew a crop or watered untilled soil");
            Need((game.World.Sprouts.Pending&(1<<drySeed))==0 && !game.World.PlantAt(drySeed),
                "the arrival of rain alone should not reveal a shoot");
            RainSurfaceStudy(drySeed,rainSeed);
            if(HarborGame.Flag("-harbor-rain-timing"))yield return ProfileRainSurfaces();
            yield return WeatherPicture("17-SpringRain");
            if(CaptureRequested("18-RainAtTheMarket"))
            {
                float zoom=game.World.View.orthographicSize;
                game.World.SetZoom(3.4f);
                game.Warp(game.World.Shop+new Vector3(.93f,0,-.42f));
                yield return new WaitForSecondsRealtime(.9f);
                yield return Picture("18-RainAtTheMarket");
                game.World.SetZoom(zoom);
            }
            foreach(var look in HarborSceneLooks.All)
            {
                Need(game.SelectSceneLook(look.id,false) && HarborSceneLooks.Current.id==look.id && game.World.RainVisible,
                    "rain disappeared during a style change");
                Need(RenderSettings.sun.shadowStrength<look.shadowStrength,"rainy light did not soften shadows in "+look.id);
                RainPixelCheck.Verify(game,look.id);
            }
            game.SelectSceneLook(returnLook,false);
            yield return Work(rainSeed,GardenTool.Hoe);
            Need(game.State.plots[rainSeed].wet,"a freshly tilled bed did not catch today's rain");
            yield return Work(rainSeed,GardenTool.Seed);
            game.Reload();
            var newBed=game.State.plots[rainSeed];
            Need(game.State.IsRainy && game.World.RainVisible && newBed.crop==radish && newBed.wet && newBed.nights==0
                && game.State.plots[drySeed].wet && game.State.plots[drySeed].nights==0,"rainy work was lost or advanced on reload");
            yield return SleepAndCheckMorning();
            int rainGrown=(1<<drySeed)|(1<<rainSeed);
            Need((game.World.Sprouts.Pending&rainGrown)==rainGrown,"first wet night did not queue both shoots");
            game.Reload();
            Need((game.World.Sprouts.Pending|game.World.Sprouts.Playing)==0,"reload replayed rain-grown shoots");
            Need(!game.State.IsRainy && !game.World.RainVisible && Shader.GetGlobalFloat(HarborSceneLooks.RainRipple)==0,
                "rain renderer or river impacts remained active in clear weather");
            var trail=game.World.TrailWater;
            Need(!trail.Raining && Shader.GetGlobalFloat(HarborTrailWater.Wetness)==0 &&
                !trail.LandStep(trail.Center("cottage"),Time.time),
                "the next clear morning still created a puddle ripple");
            Need(!game.World.AruRainHat.gameObject.activeInHierarchy,"rain hat still worn in the sun");
            Need(HarborSceneLooks.Current.id==returnLook && (sun.transform.forward-clearDirection).sqrMagnitude<.000001f
                && Mathf.Abs(sun.intensity-clearIntensity)<.001f && Mathf.Abs(sun.shadowStrength-clearShadow)<.001f,
                "the selected clear light did not return");
            foreach(int cell in new[]{drySeed,rainSeed})
            {
                var bed=game.State.plots[cell];
                Need(!bed.wet && bed.nights==1,"rain must provide exactly one night of growth");
                yield return Work(cell,GardenTool.Water);
            }
            yield return SleepAndCheckMorning();
            int held=game.State.Item(radish).produce;
            foreach(int cell in new[]{drySeed,rainSeed})
            {
                Need(game.State.Ripe(game.State.plots[cell]),"rain-grown crop did not ripen");
                yield return Work(cell,GardenTool.Pick);
            }
            game.Reload();
            Need(game.State.Item(radish).produce==held+2,"rain-grown harvest was not saved");
            Debug.Log($"SPROUT_WEATHER forecast=true dryGrowth=0 rainGrowth=1 newBedWet=true reload=true looks={HarborSceneLooks.All.Count} harvested=2 screen={Screen.width}x{Screen.height}");
        }

        void CheckBerryArt(int cell,string expected)
        {
            int visible=0;
            foreach(Transform node in game.transform)
            {
                if(!node.gameObject.activeInHierarchy || (node.position-HarborWorld.Center(cell)).sqrMagnitude>.04f)continue;
                if(node.name!="Seed mound" && !node.name.StartsWith("Strawberry",StringComparison.Ordinal))continue;
                var renderer=node.GetComponentInChildren<MeshRenderer>();
                Need(node.name==expected && renderer && renderer.enabled,"unexpected berry stage "+node.name+" instead of "+expected);
                visible++;
            }
            Need(visible==1,"expected exactly one visible "+expected+" at the berry bed, found "+visible);
        }

        IEnumerator BerryPicture(int cell,string name)
        {
            if(!CaptureRequested(name))yield break;
            float zoom=game.World.View.orthographicSize;
            game.World.SetZoom(3.4f);
            var center=HarborWorld.Center(cell);
            game.Warp(center+new Vector3(1.35f,0,-.45f));
            game.Player.rotation=Quaternion.LookRotation(center-new Vector3(game.Player.position.x,0,game.Player.position.z));
            game.SelectTool(GardenTool.Pick);
            yield return new WaitForSecondsRealtime(1.95f);
            yield return Picture(name);
            game.World.SetZoom(zoom);
        }

        void CompareHarvestRules(int cell)
        {
            var savedFarm=JsonUtility.ToJson(game.State);
            var savedCrops=JsonUtility.ToJson(new CropCatalog{crops=game.State.crops});
            string id=game.State.plots[cell].crop;
            int GrowTwoNights(bool repeat)
            {
                var farm=JsonUtility.FromJson<FarmState>(savedFarm);
                var crops=JsonUtility.FromJson<CropCatalog>(savedCrops).crops;
                var crop=Array.Find(crops,entry=>entry.id==id);
                if(!repeat)crop.regrowNights=0;
                farm.Bind(crops);
                var stock=farm.Item(id);
                var bed=farm.plots[cell];
                Need(farm.Ripe(bed) && stock.produce==0 && stock.seeds==0,"harvest comparison starts before either first pick");
                Need(farm.Tend(cell,GardenTool.Pick,crop,out _) && stock.produce==1,"first harvest must match");
                Need(bed.plantRegrowing==repeat && bed.crop==(repeat?id:""),"first pick left the wrong plant");
                for(int night=0;night<2;night++)
                {
                    if(!bed.wet)Need(farm.Tend(cell,GardenTool.Water,crop,out _),"watering the comparison bed");
                    Need(bed.wet,"comparison needs two watered nights");
                    farm.Sleep();
                }
                Need(farm.Ripe(bed)==repeat && farm.Tend(cell,GardenTool.Pick,crop,out _)==repeat,"harvest availability after two nights");
                Need(stock.seeds==0 && bed.plantRegrowing==repeat,"comparison stock or crown changed unexpectedly");
                return stock.produce;
            }
            int once=GrowTwoNights(false), again=GrowTwoNights(true);
            Need(once==1 && again==2 && game.State.Ripe(game.State.plots[cell]) && game.State.Item(id).produce==0,
                "harvest rule comparison totals or original farm changed");
            Debug.Log($"SPROUT_HARVEST_RULE once={once} repeat={again} seedsAdded=0 wetNights=2");
        }

        IEnumerator StrawberrySeason()
        {
            const int cell=9, neighbor=10;
            const string berry="strawberry", radish="radish";
            var crop=game.State.Definition(berry);
            Need(crop!=null && crop.buy==12 && crop.sell==6 && crop.nights==4 && crop.regrowNights==2,"strawberry seed economics");
            int wallet=game.State.coins;
            Trade();
            var offer=NamedButton("购买草莓种");
            Need(offer && Array.Exists(offer.GetComponentsInChildren<Text>(),t=>t.text.Contains("4晚初收") && t.text.Contains("2晚再收")),
                "seed purchase must show both harvest intervals");
            yield return ClickVisible("购买草莓种");
            Need(game.State.coins==wallet-12 && game.State.Item(berry).seeds==1,"berry purchase changes wallet and stock once");
            game.Hud.Close();game.Hud.Open(ScreenPanel.Bag);
            yield return ClickVisible("选用草莓种");
            yield return Work(cell,GardenTool.Hoe);
            yield return Work(cell,GardenTool.Seed);
            Need(game.State.plots[cell].crop==berry && game.State.Item(berry).seeds==0,"one seed must plant one strawberry");
            CheckBerryArt(cell,"Seed mound");
            string[] growth={"StrawberrySprout","StrawberryFlower","StrawberryYoung","StrawberryRipe"};
            int youngTriangles=0;
            int StageTriangles()
            {
                var plant=game.World.PlantAt(cell);
                var mesh=plant.GetComponentInChildren<MeshFilter>().sharedMesh;
                Need(mesh && mesh.subMeshCount==1 && plant.GetComponentsInChildren<MeshRenderer>().Length==1,
                    "the strawberry stage must use one mesh and material");
                return (int)mesh.GetIndexCount(0)/3;
            }
            for(int night=1;night<=4;night++)
            {
                yield return WaterIfClear(cell);
                yield return SleepAndCheckMorning();yield return rendered;
                var bed=game.State.plots[cell];
                Need(bed.nights==night && game.State.Ripe(bed)==(night==4),"first berry harvest timing on wet night "+night);
                CheckBerryArt(cell,growth[night-1]);
                if(night==2)yield return BerryPicture(cell,"19-StrawberryFlower");
                if(night==3)
                {
                    int count=game.State.Item(berry).produce;
                    game.Reload();
                    Need(game.State.plots[cell].nights==3 && !game.State.Ripe(game.State.plots[cell]),
                        "green fruit did not survive reloading at the third wet night");
                    CheckBerryArt(cell,"StrawberryYoung");
                    youngTriangles=StageTriangles();
                    yield return BerryPicture(cell,"19a-StrawberryYoung");
                    yield return Work(cell,GardenTool.Pick);
                    Need(game.State.Item(berry).produce==count && game.State.plots[cell].nights==3,
                        "picking green berries changed the harvest or growth");
                    CheckBerryArt(cell,"StrawberryYoung");
                }
            }
            int ripeTriangles=StageTriangles();
            Need(youngTriangles>0 && youngTriangles==ripeTriangles,"the green berry should use the same geometry budget as the red stage");
            yield return BerryPicture(cell,"20-StrawberryRipe");
            CompareHarvestRules(cell);
            // Isolate the 99-item boundary from the ordinary shop-to-shipping route.
            var full=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(game.State));
            full.Bind(game.State.crops);
            full.Item(berry).produce=FarmState.StackLimit;
            Need(!full.Tend(cell,GardenTool.Pick,crop,out _) && full.Ripe(full.plots[cell]) && !full.plots[cell].plantRegrowing
                && full.plots[cell].crop==berry && full.plots[cell].nights==4 && full.Item(berry).produce==FarmState.StackLimit,"full basket consumed ripe berries");

            yield return Work(cell,GardenTool.Pick);
            CheckBerryArt(cell,"StrawberryFlower");
            yield return BerryPicture(cell,"21-StrawberryPicked");
            yield return Work(cell,GardenTool.Pick);
            game.Reload();
            var picked=game.State.plots[cell];
            Need(picked.crop==berry && picked.nights==0 && picked.plantRegrowing && !game.State.Ripe(picked) &&
                game.State.Item(berry).produce==1 && game.State.Item(berry).seeds==0,"re-picking or reloading a retained crown");
            CheckBerryArt(cell,"StrawberryFlower");

            // Leave the crown alone on dry days, catch the next shower, then water by hand if needed.
            int dryNights=0;
            while(!game.State.IsRainy && dryNights<28)
            {
                Need(!game.State.plots[cell].wet,"dry-day control unexpectedly watered");
                yield return SleepAndCheckMorning();dryNights++;
                Need(game.State.plots[cell].nights==0,"dry crown advanced before the rain");
            }
            Need(dryNights>0 && game.State.IsRainy && game.State.plots[cell].wet,"no shower reached the retained plant");
            yield return SleepAndCheckMorning();game.Reload();
            Need(game.State.plots[cell].nights==1 && !game.State.Ripe(game.State.plots[cell]),"one wet night must not give a second harvest");
            CheckBerryArt(cell,"StrawberryYoung");
            Debug.Log($"SPROUT_STRAWBERRY_YOUNG firstWet=3 regrowWet=1 reload=true earlyPick=false renderers=1 youngTriangles={youngTriangles} ripeTriangles={ripeTriangles}");
            yield return WaterIfClear(cell);yield return SleepAndCheckMorning();game.Reload();yield return rendered;
            Need(game.State.Ripe(game.State.plots[cell]),"second harvest did not ripen after two wet nights");
            CheckBerryArt(cell,"StrawberryRipe");
            yield return Work(cell,GardenTool.Pick);
            Need(game.State.Item(berry).produce==2 && game.State.plots[cell].plantRegrowing,"second harvest or perennial crown missing");

            Trade();Press("卖出一个草莓");game.Hud.Close();
            Need(game.State.coins==wallet-6 && game.State.Item(berry).produce==1,"first berry sale");
            game.Warp(game.World.Shipping+Vector3.back*.76f);
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Shipping,"shipping chest for second berry");
            yield return ClickVisible("放入草莓");game.Hud.Close();game.Reload();
            Need(game.State.shipping.Count(berry)==1 && game.State.shipping.Value==6 && game.State.Item(berry).produce==0,"second berry deposit");
            yield return SleepAndCheckMorning();game.Reload();
            Need(game.State.coins==wallet && game.State.shipping.Value==0,"two berries must recover the seed price once");
            yield return PreserveBerries(cell);

            Trade();Press("购买小萝卜种");Press("购买小萝卜种");game.Hud.Close();
            game.Hud.Open(ScreenPanel.Bag);Press("选用小萝卜种");
            yield return Work(neighbor,GardenTool.Hoe);yield return Work(neighbor,GardenTool.Seed);
            yield return Work(cell,GardenTool.Hoe);
            Need(game.Hud.Panel==ScreenPanel.ClearCrop && game.State.plots[cell].crop==berry,"hoe removed a crown without confirmation");
            var expired=NamedButton("移除");
            game.Hud.Close();
            Need(game.BeginWork(cell) && game.Hud.Panel==ScreenPanel.ClearCrop,"reopen pending removal");
            expired.onClick.Invoke();
            Need(game.Hud.Panel==ScreenPanel.ClearCrop && game.State.plots[cell].crop==berry,"stale confirmation acted on a new prompt");
            yield return ClickVisible("留着");
            Need(game.Hud.Panel==ScreenPanel.None && game.State.plots[cell].crop==berry,"cancel should keep the crown");
            yield return Work(cell,GardenTool.Hoe);
            game.Warp(game.World.Door);
            yield return ClickVisible("移除");
            Need(game.State.plots[cell].crop==berry,"out-of-reach confirmation removed the crown");
            if(game.Hud.Panel!=ScreenPanel.None)game.Hud.Close();
            yield return Work(cell,GardenTool.Hoe);
            bool wet=game.State.plots[cell].wet;
            yield return ClickVisible("移除");game.Reload();
            var cleared=game.State.plots[cell];
            Need(cleared.tilled && cleared.wet==wet && string.IsNullOrEmpty(cleared.crop) && cleared.nights==0 && !cleared.plantRegrowing
                && game.State.plots[neighbor].crop==radish && game.State.Item(berry).produce==0,"clear must preserve soil and adjacent crop");
            yield return Work(cell,GardenTool.Seed);game.Reload();
            Need(game.State.plots[cell].crop==radish && game.State.plots[neighbor].crop==radish && game.State.Item(radish).seeds==0,"replacement sowing");
            Debug.Log($"SPROUT_STRAWBERRY seedCost=12 firstWet=4 regrowWet=2 dryNights={dryNights} harvested=2 cash=6 shipped=6 repeatBlocked=true cropReplaced=true screen={Screen.width}x{Screen.height}");
        }

        void AimAtSprinklerBed(int cell)
        {
            var center=HarborWorld.Center(cell);
            game.Warp(center+new Vector3(1.12f,0,-.72f));
            game.Player.rotation=Quaternion.LookRotation(center-new Vector3(game.Player.position.x,0,game.Player.position.z));
            testPointer.position=game.World.View.WorldToScreenPoint(center);
        }

        IEnumerator OpenSprinklerBag()
        {
            game.OpenFieldPanel(ScreenPanel.Bag);
            yield return ClickVisible("安装小喷灌器");
            Need(game.PlacingSprinkler,"bag did not enter sprinkler placement");
        }

        static void CheckWateredBeds(FarmState farm,int coverage)
        {
            for(int i=0;i<farm.plots.Length;i++)
            {
                bool expected=farm.plots[i].tilled && (coverage&(1<<i))!=0;
                Need(farm.plots[i].wet==expected,"incorrect dawn moisture at bed "+i);
            }
        }

        void CompareSprinklerDawns(int machine,int crop)
        {
            string save=JsonUtility.ToJson(game.State);
            int Grow(bool installed)
            {
                var farm=JsonUtility.FromJson<FarmState>(save);
                farm.Bind(game.State.crops);
                if(!installed)Need(farm.TakeSprinkler(machine),"could not remove the comparison sprinkler");
                var bed=farm.plots[crop];
                Need(!bed.wet && bed.nights==0,"dry comparison seed");
                farm.Sleep();
                Need(!farm.IsRainy && bed.wet==installed && bed.nights==0,"morning irrigation grew yesterday's dry seed");
                farm.Sleep();
                return bed.nights;
            }
            int without=Grow(false), with=Grow(true);
            Need(without==0 && with==1 && !game.State.plots[crop].wet && game.State.plots[crop].nights==0,"irrigation comparison changed the source farm");
            Debug.Log($"SPROUT_IRRIGATION_RULE without={without} with={with} clearDawns=2 manualWater=0");
        }

        IEnumerator SprinklerTrip()
        {
            const int middle=5, crop=6, edge=7, corner=15;
            const int middleMask=(1<<1)|(1<<4)|(1<<6)|(1<<9);
            const int edgeMask=(1<<3)|(1<<6)|(1<<11);
            const int cornerMask=(1<<11)|(1<<14);
            int steps=0;
            while(steps<28 && (game.State.IsRainy || game.State.RainTomorrow ||
                FarmCalendar.On(game.State.day+2).Rain || FarmCalendar.On(game.State.day+3).Rain))
            {
                yield return SleepAndCheckMorning();steps++;
            }
            Need(steps<28 && !game.State.IsRainy,"the test needs four consecutive clear days");
            var farm=game.State;
            Need(farm.SprinklersInBag==0 && Array.TrueForAll(farm.plots,p=>!p.wet),"fresh dry field required");
            int wallet=farm.coins, held=farm.Item("radish").produce;
            Trade();
            yield return ClickVisible("购买小喷灌器");yield return ClickVisible("购买小喷灌器");
            Need(farm.SprinklersInBag==2 && farm.coins==wallet-2*FarmState.SprinklerPrice,"two market purchases");
            Press("购买小萝卜种");Press("购买小萝卜种");game.Hud.Close();
            game.OpenFieldPanel(ScreenPanel.Bag);yield return ClickVisible("选用小萝卜种");
            yield return Work(crop,GardenTool.Seed);
            yield return Work(8,GardenTool.Hoe); // Across the row seam from 7; a wrapped index would water this soil.
            Need(farm.plots[crop].crop=="radish" && !farm.plots[crop].wet,"plant a dry radish next to the intended site");

            float oldZoom=game.World.View.orthographicSize;
            game.World.SetZoom(4.0f);
            yield return OpenSprinklerBag();
            var basket=(RectTransform)NamedButton("竹篮").transform;
            testPointer.position=RectTransformUtility.WorldToScreenPoint(null,basket.TransformPoint(basket.rect.center));
            yield return rendered;yield return rendered;
            testPointer.Click();yield return rendered;yield return rendered;
            Need(game.PlacingSprinkler && game.World.SprinklerPreviewMask==0 && farm.SprinklersInBag==2,
                "a HUD click placed a sprinkler or closed placement");
            game.Warp(game.World.Door);
            Need(!game.PlaceSprinkler(middle) && farm.SprinklersInBag==2,"out-of-reach placement");
            AimAtSprinklerBed(crop);yield return rendered;yield return rendered;
            Need(!game.PlaceSprinkler(crop) && farm.SprinklersInBag==2 && farm.plots[crop].crop=="radish","placing erased an existing crop");
            game.CancelPlace();
            Need(!game.PlacingSprinkler && game.World.SprinklerPreviewMask==0 && farm.SprinklersInBag==2,"cancel consumed a device or left the preview");
            yield return OpenSprinklerBag();
            AimAtSprinklerBed(middle);yield return rendered;yield return rendered;
            Need(game.World.SprinklerPreviewMask==middleMask,"interior preview must show the four axial neighbours");
            yield return Picture("22-SprinklerPlan");
            testPointer.Click();
            for(int i=0;i<8 && !farm.HasSprinkler(middle);i++)yield return null;
            Need(farm.HasSprinkler(middle) && game.World.InstalledSprinklerVisible(middle) && !game.PlacingSprinkler &&
                farm.SprinklersInBag==1 && game.World.SprinklerPreviewMask==0,"click did not commit exactly one device");
            Need(farm.Item("radish").seeds==1 && !farm.Tend(middle,GardenTool.Seed,farm.Definition("radish"),out _) &&
                farm.Item("radish").seeds==1 && !farm.CanInstallSprinkler(middle),"occupied centre accepted a seed or a second device");
            game.Reload();farm=game.State;
            Need(farm.HasSprinkler(middle) && farm.SprinklersInBag==1 && game.World.InstalledSprinklerVisible(middle) &&
                !farm.plots[crop].wet && !game.World.MorningSprayVisible,"reload triggered a new morning");
            CompareSprinklerDawns(middle,crop);

            var stocked=JsonUtility.FromJson<FarmState>(JsonUtility.ToJson(farm));
            stocked.Bind(farm.crops);
            stocked.coins=FarmState.StackLimit*FarmState.SprinklerPrice;
            for(int n=2;n<FarmState.StackLimit;n++)Need(stocked.BuySprinkler(),"equipment cap reached too soon");
            int balance=stocked.coins;
            Need(!stocked.CanBuySprinkler && !stocked.BuySprinkler() && stocked.coins==balance &&
                stocked.TakeSprinkler(middle) && stocked.SprinklersInBag==FarmState.StackLimit,"equipment limit blocked retrieval or charged a failed purchase");

            yield return SleepAndCheckMorning();AimAtSprinklerBed(middle);
            CheckWateredBeds(farm,middleMask);
            Need(game.World.MorningSprayVisible && farm.plots[crop].nights==0,"spray missing or retroactive growth");
            yield return Picture("23-SprinklerMorning");
            yield return OpenSprinklerBag();
            AimAtSprinklerBed(edge);yield return rendered;yield return rendered;
            Need(game.World.SprinklerPreviewMask==edgeMask && game.PlaceSprinkler(edge),"edge preview wrapped across rows");
            Need(farm.SprinklersInBag==0 && game.World.InstalledSprinklerVisible(edge),"edge machine missing");
            yield return SleepAndCheckMorning();game.Reload();farm=game.State;
            CheckWateredBeds(farm,middleMask|edgeMask);
            Need(farm.plots[crop].nights==1 && !farm.plots[11].tilled && !farm.plots[11].wet,"overlap doubled crop growth or soaked grass");
            AimAtSprinklerBed(middle);yield return rendered;yield return rendered;
            Need(game.Interact() && !farm.HasSprinkler(middle) && farm.plots[crop].wet,"E retrieval erased soil moisture");
            AimAtSprinklerBed(edge);
            Need(game.TakeSprinkler(edge) && !game.TakeSprinkler(edge) && farm.SprinklersInBag==2,"repeated retrieval duplicated the machine");
            yield return Work(14,GardenTool.Hoe);
            yield return OpenSprinklerBag();
            AimAtSprinklerBed(corner);yield return rendered;yield return rendered;
            Need(game.World.SprinklerPreviewMask==cornerMask && game.PlaceSprinkler(corner),"corner clipping or relocation");
            game.Reload();farm=game.State;
            Need(farm.HasSprinkler(corner) && !farm.HasSprinkler(middle) && !farm.HasSprinkler(edge) &&
                farm.SprinklersInBag==1 && farm.plots[crop].wet && !farm.plots[14].wet,"relocation prematurely watered its new site");
            yield return SleepAndCheckMorning();CheckWateredBeds(farm,cornerMask);
            Need(farm.Ripe(farm.plots[crop]) && farm.plots[14].wet,"moved machine should irrigate only the new location");
            yield return Work(crop,GardenTool.Pick);
            Need(farm.Item("radish").produce==held+1,"real sprinkler harvest missing");
            Trade();Press("卖出一个小萝卜");game.Hud.Close();game.Reload();farm=game.State;
            Need(farm.Item("radish").produce==held && farm.coins==wallet-2*FarmState.SprinklerPrice-2*3+4,"sprinkler sale settlement");
            for(int i=0;i<28 && !farm.IsRainy;i++)yield return SleepAndCheckMorning();
            Need(farm.IsRainy && !game.World.MorningSprayVisible && Array.TrueForAll(farm.plots,p=>!p.tilled || p.wet),
                "rain should water all cultivated soil and skip the morning jets");
            game.World.SetZoom(oldZoom);
            Debug.Log($"SPROUT_SPRINKLER paid=72 centre=4 edge=3 corner=2 overlapGrowth=1 harvested=1 sold=4 moved=true reload=true screen={Screen.width}x{Screen.height}");
        }

        IEnumerator Check()
        {
            Time.captureDeltaTime=1f/30f;
            for(int i=0;i<15;i++)yield return null;
            Need(game.State.day==1&&game.State.Item("radish").seeds==6,"expected isolated fresh test save");
            yield return CheckFarmerGait();
            var request=FieldWidget("Market note");
            Need(request.gameObject.activeInHierarchy && Array.Exists(request.GetComponentsInChildren<Text>(),label=>label.text.Contains("萝卜")),"opening request does not name the crop");
            var from=game.Player.position;for(int i=0;i<10;i++){game.Step(Vector2.right,false,1f/30);yield return null;}
            Need(Vector3.Distance(from,game.Player.position)>.55f,"normal movement blocked");
            game.Warp(new(-7,0,-4));Need(!game.BeginWork(15),"working at a distance");
            Kitchen();
            Need(!NamedButton("烹饪草莓果酱"),"berry recipe offered before the market opened");
            game.Hud.Close();
            var bounds=GetComponentInChildren<CharacterController>().bounds;
            Debug.Log($"SPROUT_ACTOR bounds={bounds.size} art={game.Player.GetComponentsInChildren<MeshRenderer>(true).Length}");
            foreach(int cell in new[]{0,1,2,4,5,6}){
                yield return Work(cell,GardenTool.Hoe);yield return Work(cell,GardenTool.Seed);
                if(cell!=6)yield return Work(cell,GardenTool.Water);
            }
            yield return Work(0,GardenTool.Water);
            Need(game.State.plots[0].wet&&game.State.Item("radish").seeds==0,"first planting");
            game.Hud.Open(ScreenPanel.Bag);
            var seedButton=NamedButton("选用小萝卜种");
            var originalTool=game.Tool;
            Need(seedButton && !seedButton.interactable,"empty seeds are selectable");
            ExecuteEvents.Execute(seedButton.gameObject,new PointerEventData(EventSystem.current),ExecuteEvents.pointerClickHandler);
            Need(game.Hud.Panel==ScreenPanel.Bag && game.Tool==originalTool,"empty seed click closed the inventory or changed tool");
            game.EquipSeed(game.State.Definition("radish"));
            Need(game.Hud.Panel==ScreenPanel.Bag && game.Tool==originalTool && game.State.Item("radish").seeds==0,
                "entry point equipped an empty seed bag");
            game.Hud.Close();
            game.Reload();Need(game.State.plots[0].wet&&game.State.day==1,"before-bed reload");
            yield return SleepAndCheckMorning();Need(game.State.day==2&&game.State.plots[0].nights==1&&!game.State.plots[0].wet&&game.State.plots[6].nights==0,"wet/dry overnight");
            game.Reload();Need(game.State.plots[0].nights==1&&game.State.plots[6].nights==0,"duplicate dawn on loading");
            game.Warp(new(-.55f,0,-2.78f));game.Player.rotation=Quaternion.Euler(0,157,0);
            yield return Picture("01-Sprouts");
            Need(!game.World.SeedDisplay || !game.World.SeedDisplay.gameObject.activeInHierarchy,"seed stock appeared before the early market opened");
            Need(!game.World.Receiving.Table.gameObject.activeInHierarchy,"the receiving table was out before opening");
            var module=EventSystem.current.GetComponent<StandaloneInputModule>();
            Need(module,"missing uGUI mouse input module");
            testPointer=gameObject.AddComponent<HarborStudyPointer>();
            module.inputOverride=testPointer;
            yield return RejectedRoot(0,"RadishSprout");
            foreach(int i in new[]{0,1,2,4,5}) yield return Work(i,GardenTool.Water);
            Need(!game.State.IsRainy && game.State.RainTomorrow && !game.State.plots[6].wet,"first rain forecast on day two");
            yield return SleepAndCheckMorning();Need(game.State.Ripe(game.State.plots[0])&&!game.State.Ripe(game.State.plots[6]),"maturity");
            Need(game.State.IsRainy && game.State.plots[6].wet && game.State.plots[6].nights==0,
                "rain must wet today's soil without growing yesterday's dry crop");
            game.Warp(new(-.55f,0,-2.78f));game.Player.rotation=Quaternion.Euler(0,157,0);
            yield return Picture("02-Harvest");
            Trade();int oldCoins=game.State.coins;game.HandIn();Need(game.State.deliveryDay==0&&game.State.coins==oldCoins,"early delivery");game.Hud.Close();
            yield return FirstRadishHarvest();
            Trade();Press("交付小萝卜");int coins=game.State.coins;
            game.HandIn();Need(game.State.Item("radish").produce==1&&coins==10&&game.State.coins==coins&&game.State.CountGarden(GardenCatalog.Planter)==1,"reward duplicated");Press("卖出一个小萝卜");Need(game.State.coins==14,"sales");
            game.Hud.Close();game.Reload();Need(game.State.deliveryDay==3&&!game.State.Open,"order state lost");yield return SleepAndCheckMorning();Need(game.State.Open&&game.World.Awning.gameObject.activeSelf,"market failed to open");
            Trade();Press("购买南瓜种");Need(game.State.Item("pumpkin").seeds==1&&game.State.coins==7,"pumpkin purchase");
            yield return Picture("03-Market");game.Hud.Close();game.Hud.Open(ScreenPanel.Bag);Press("选用南瓜种");
            yield return FirstPumpkinSeason(0);
            Need(game.State.Ripe(game.State.plots[0])&&game.State.plots[0].crop=="pumpkin","second crop");
            game.Hud.Open(ScreenPanel.Bag);Press("摆放木花箱");
            Need(!game.PlaceGarden(Vector3.zero) && game.PlaceGarden(new(1.1f, 0, -4.6f)), "box placement validation");
            game.Reload();
            var planter = game.State.FindGarden(GardenCatalog.Planter, true);
            Need(planter != null && planter.position.z < -4, "box save");
            game.Warp(new(-.55f,0,-2.78f));game.Player.rotation=Quaternion.Euler(0,157,0);game.SelectTool(GardenTool.Water);
            CheckPropSurfaces();
            yield return PropDetailPicture("80-FarmPlanter", planter.position, .34f, .59f);
            yield return Picture("04-Riverside");
            var meadow = game.World.GroundContact.Meadow;
            Debug.Log($"SPROUT_SHORE centerX={meadow.bounds.center.x:F2} extents={meadow.bounds.extents}");
            Need(meadow.bounds.center.x < -1f,"authored eastern shoreline reflected");
            bool previousLighting=HarborLighting.Stylized;
            game.World.Zoom(3);game.World.Frame(game.Player.position,true);
            Time.timeScale=0;
            HarborLighting.Apply(false);yield return Picture("05-BasicLight");
            HarborLighting.Apply(true);yield return Picture("06-StorybookLight");
            Time.timeScale=1;HarborLighting.Apply(previousLighting);
            yield return Work(0,GardenTool.Pick);
            game.Warp(game.World.Shipping+Vector3.back*.76f);
            Need(game.Interact() && game.Hud.Panel==ScreenPanel.Shipping,"shipping chest interaction");
            Need(game.State.shipping.LastReceipt==null && !NamedButton("查看出货单"),"empty nights must not invent a shipping receipt");
            Press("放入南瓜");Need(game.State.shipping.Value==15&&game.State.Item("pumpkin").produce==0,"deposit");
            Press("撤回南瓜");Need(game.State.shipping.Value==0&&game.State.Item("pumpkin").produce==1,"withdraw");
            Press("放入南瓜");yield return Picture("07-Shipping");
            game.Hud.Close();game.Reload();Need(game.State.shipping.Value==15,"overnight order save");
            int wallet=game.State.coins;yield return SleepAndCheckMorning();Need(game.State.coins==wallet+15 && game.State.shipping.Value==0,"next-day payout");
            game.Reload();Need(game.State.coins==wallet+15 && game.State.shipping.Settle(game.State.day,ref game.State.coins)==0,"duplicate payout");
            Debug.Log($"SPROUT_SHIPPING lockedPrice=15 walletBefore={wallet} walletAfter={game.State.coins} withdraw=true reloaded=true");
            Debug.Log($"SPROUT_FARM day={game.State.day} dry={game.State.plots[6].nights} coins={game.State.coins} market={game.State.Open} box={planter!=null}");
            LegacyKitchenChecks();
            yield return CheckSeasons();
            yield return CheckFruitWind();
            bool borderStills=Screen.width==1600 && Screen.height==900
                && (CaptureRequested("75-BorderStill") || CaptureRequested("76-BorderWind"));
            if(borderStills || HarborGame.Flag("-harbor-border-wind-check"))CheckBorderWind();
            yield return Supper();
            yield return OrchardTrip();
            yield return CheckFieldUI();
            yield return ChooseLook();
            yield return RainyPlanting();
            yield return StrawberrySeason();
            yield return SprinklerTrip();
            yield return MixedDispatch();
            yield return ComparePumpkinBeds();
            yield return RowCanSeason();
            EventSystem.current.GetComponent<StandaloneInputModule>().inputOverride=null;
            Destroy(testPointer);
            if(HarborGame.Flag("-harbor-route-study"))yield return HarborRouteStudy.Measure(game);
        }
    }
}
