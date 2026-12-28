using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace SproutHarbor
{
    // Choreography only. Farm interactions retain their normal reach, animation and economy rules.
    [DefaultExecutionOrder(1000)]
    public sealed partial class HarborShowcase : MonoBehaviour
    {
        const float PlaySeconds = 120f;
        const float PlayZoom = 4.3f;
        const int FirstRoot = 4, SecondRoot = 5, EstablishedBerry = 6, Squash = 9;
        static readonly Vector3 SeasonalFocus = new(-.13f,.84f,.65f);
        static readonly Vector3 ScenicAngle = new(6.4f,12.5f,-15);
        static readonly Vector3 Offscreen = new(-200,-200);
        readonly WaitForEndOfFrame rendered = new();
        HarborGame game;
        HarborInputModule module;
        HarborStudyPointer pointer;
        BaseInput previousInput;
        Camera eye;
        double start;
        string shots;
        string[] shotNames;
        bool checking, running, cancelled, framed, cameraReady, followSteps;
        Vector3 focus, angle, lastPosition;
        Quaternion lastRotation;
        float shotSize, lastSize;
        double Elapsed => Time.realtimeSinceStartupAsDouble-start;

        IEnumerator Start()
        {
            game=GetComponent<HarborGame>();
            eye=game.World.View;
            shots=HarborGame.Arg("-harbor-stills");
            shotNames=HarborGame.Arg("-harbor-still-names")?.Split(',');
            string probe=HarborGame.Arg("-harbor-handoff-study");
            checking=HarborGame.Flag("-harbor-slice-check") || probe!=null;
            module=EventSystem.current.GetComponent<HarborInputModule>();
            previousInput=module.inputOverride;
            pointer=gameObject.AddComponent<HarborStudyPointer>();
            pointer.position=Offscreen;
            pointer.AllowEscTakeover=!checking;
            module.inputOverride=pointer;
            game.SetShowcaseControl(pointer);
            if(!checking)game.Hud.SetTakeoverHint(true);
            running=true;
            yield return null;
            start=Time.realtimeSinceStartupAsDouble;
            var steps=new Stack<IEnumerator>();
            steps.Push(probe==null?Play():CheckTakeover(probe));
            // The takeover probe observes a few frames after playback has handed off.
            while(steps.Count>0 && (!cancelled || probe!=null))
            {
                object next=null;
                bool advanced=false;
                try
                {
                    if(Elapsed>142)throw new TimeoutException("The river market route exceeded its time budget");
                    advanced=steps.Peek().MoveNext();
                    if(advanced)next=steps.Peek().Current;
                }
                catch(Exception error)
                {
                    Debug.LogError("SPROUT_SHOWCASE_FAILED "+error);
                    RestoreControls();
                    if(checking)Application.Quit(1);
                    yield break;
                }
                if(!advanced){steps.Pop();continue;}
                if(next is IEnumerator child){steps.Push(child);continue;}
                yield return next;
            }
            if(cancelled)Debug.Log("SPROUT_SHOWCASE_TAKEOVER");
            RestoreControls();
            if(checking)Application.Quit(0);
        }

        void Update()
        {
            if(running && !checking && Input.GetKeyDown(KeyCode.Escape))TakeOver();
        }

        void TakeOver()
        {
            if(!running)return;
            cancelled=true;
            RestoreControls();
        }

        void RestoreControls()
        {
            if(!running)return;
            running=false;
            game.SetShowcaseControl(null);
            if(module && module.inputOverride==pointer)module.ReleaseVirtualInput(previousInput);
            if(pointer)Destroy(pointer);
            game.Hud.SetTakeoverHint(false);
            game.World.BlendFromShowcase(PlayZoom);
        }

        void OnDisable() => RestoreControls();

        // HarborWorld frames the playable camera first. While presenting, dissolve from that
        // framing into short lens moves; the normal controller owns it again on takeover.
        void LateUpdate()
        {
            if(!running || !eye)return;
            var cameraTransform=eye.transform;
            if(!cameraReady)
            {
                cameraReady=true;
                lastPosition=cameraTransform.position;
                lastRotation=cameraTransform.rotation;
                lastSize=eye.orthographicSize;
            }
            float blend=1-Mathf.Exp(-4.2f*Time.unscaledDeltaTime);
            if(followSteps)focus=game.Player.position+Vector3.up*.72f;
            var destination=framed ? focus+angle*20f : cameraTransform.position;
            var facing=framed ? Quaternion.LookRotation(-angle) : cameraTransform.rotation;
            lastPosition=Vector3.Lerp(lastPosition,destination,blend);
            lastRotation=Quaternion.Slerp(lastRotation,facing,blend);
            lastSize=Mathf.Lerp(lastSize,framed ? shotSize : PlayZoom,blend);
            cameraTransform.SetPositionAndRotation(lastPosition,lastRotation);
            eye.orthographicSize=lastSize;
        }

        void Shot(Vector3 subject,Vector3 from,float size)
        {
            framed=true;
            followSteps=false;
            focus=subject;angle=from.normalized;shotSize=size;
        }

        void SettleShot()
        {
            // Return to the same registered camera after the river insert and the style menu.
            lastPosition=focus+angle*20f;
            lastRotation=Quaternion.LookRotation(-angle);
            lastSize=shotSize;
            eye.transform.SetPositionAndRotation(lastPosition,lastRotation);
            eye.orthographicSize=lastSize;
        }

        void Mark(string stage) => Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_BEAT {stage} elapsed={Elapsed:F2} day={game.State.day} coins={game.State.coins}"));
        static void Require(bool ok,string reason){if(!ok)throw new InvalidOperationException(reason);}
        IEnumerator At(float seconds){while(Elapsed<seconds)yield return null;}

        int CheckSeedShelf(int wallet)
        {
            Canvas.ForceUpdateCanvases();
            var corners=new Vector3[4];
            void CheckText(Text label,RectTransform viewport,string crop)
            {
                Require(label && label.isActiveAndEnabled && !label.canvasRenderer.cull,"missing visible seed label: "+crop);
                var rect=label.rectTransform;
                rect.GetWorldCorners(corners);
                foreach(var point in corners)
                {
                    var screen=RectTransformUtility.WorldToScreenPoint(null,point);
                    bool visible=screen.x>=-.5f && screen.y>=-.5f && screen.x<=Screen.width+.5f && screen.y<=Screen.height+.5f;
                    if(viewport)
                    {
                        var local=viewport.InverseTransformPoint(point);
                        var window=viewport.rect;
                        visible &= local.x>=window.xMin-.5f && local.x<=window.xMax+.5f && local.y>=window.yMin-.5f && local.y<=window.yMax+.5f;
                    }
                    Require(visible,"seed label outside the visible market: "+label.text);
                }
                // Preferred width includes punctuation and spacing; the generator confirms a drawn line.
                Require(label.cachedTextGenerator.lineCount==1 && label.cachedTextGenerator.characterCountVisible>0
                    && label.preferredWidth<=rect.rect.width+.5f,"seed label wrapped or truncated: "+label.text);
            }

            int rows=0;
            RectTransform sheet=null;
            foreach(var crop in game.State.fieldCrops)
            {
                if(!game.State.SeedAvailable(crop))continue;
                var node=GameObject.Find("购买"+crop.name+"种");
                Require(node && node.GetComponent<Button>(),"missing seed card: "+crop.id);
                var mask=node.GetComponentInParent<RectMask2D>();
                Require(mask,"seed shelf has no visible viewport");
                var viewport=mask.rectTransform;
                sheet=(RectTransform)viewport.parent;
                var labels=node.GetComponentsInChildren<Text>();
                var name=Array.Find(labels,t=>t.text==crop.name+"种");
                var price=Array.Find(labels,t=>t.text==$"买1袋 · {crop.buy}枚");
                var detail=Array.Find(labels,t=>t.name=="收成行情-"+crop.id);
                Require(detail && detail.text.Contains($"湿土{crop.nights}晚") && detail.text.Contains($"卖{crop.sell}枚/个")
                    && (!crop.RepeatHarvest || detail.text.Contains($"每{crop.regrowNights}晚再收")),"incomplete seed terms: "+crop.id);
                CheckText(name,viewport,crop.id);
                CheckText(price,viewport,crop.id);
                CheckText(detail,viewport,crop.id);
                rows++;
            }
            Require(rows>0 && sheet,"empty seed shelf");
            var balance=Array.Find(sheet.GetComponentsInChildren<Text>(),t=>t.transform.parent==sheet && t.text==wallet.ToString());
            CheckText(balance,null,"wallet");
            return rows;
        }

        IEnumerator Still(string name)
        {
            if(string.IsNullOrEmpty(shots) || (shotNames!=null && Array.IndexOf(shotNames,name)<0))yield break;
            yield return rendered;
            Directory.CreateDirectory(shots);
            var frame=ScreenCapture.CaptureScreenshotAsTexture();
            try
            {
                File.WriteAllBytes(Path.Combine(shots,name+".jpg"),frame.EncodeToJPG(89));
                Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_STILL {name} {frame.width}x{frame.height} elapsed={Elapsed:F2}"));
            }
            finally{Destroy(frame);}
        }

        IEnumerator Walk(Vector3 target,bool sprint=false,bool trackSteps=false,double maxSeconds=10)
        {
            framed=trackSteps;
            followSteps=trackSteps;
            if(trackSteps)
            {
                angle=new Vector3(.95f,.44f,-.34f).normalized;
                shotSize=1.89f;
            }
            game.RouteSprint=sprint;
            game.ShowcaseDestination=target;
            pointer.position=Offscreen;
            double deadline=Elapsed+maxSeconds;
            while(Vector3.ProjectOnPlane(target-game.Player.position,Vector3.up).sqrMagnitude>=.07f*.07f)
            {
                Require(Elapsed<deadline,$"blocked on walk to {target} from {game.Player.position} with panel={game.Hud.Panel} working={game.Working}");
                yield return null;
            }
            game.ShowcaseDestination=null;
            game.RouteSprint=false;
        }

        void Interact(ScreenPanel panel)
        {
            pointer.position=Offscreen;
            Require(game.Interact() && game.Hud.Panel==panel,"proximity interaction expected "+panel+" at "+game.Player.position+", got "+game.Hud.Panel);
        }

        IEnumerator Press(string name)
        {
            var target=GameObject.Find(name);
            var button=target ? target.GetComponent<Button>() : null;
            Require(button && button.interactable,"unavailable "+name);
            var rect=(RectTransform)button.transform;
            var scroll=button.GetComponentInParent<ScrollRect>();
            if(scroll)
            {
                Canvas.ForceUpdateCanvases();
                var view=scroll.viewport;
                var bounds=RectTransformUtility.CalculateRelativeRectTransformBounds(view,rect);
                float dy=bounds.min.y<view.rect.yMin ? bounds.min.y-view.rect.yMin-5 :
                    Mathf.Max(0,bounds.max.y-view.rect.yMax+5);
                float travel=scroll.content.rect.height-view.rect.height;
                if(travel>0)scroll.verticalNormalizedPosition=Mathf.Clamp01(scroll.verticalNormalizedPosition+dy/travel);
                scroll.StopMovement();
                Canvas.ForceUpdateCanvases();
            }
            button.Select();
            yield return new WaitForSecondsRealtime(.35f);
            button.onClick.Invoke();
            yield return null;
        }

        IEnumerator Work(int cell,GardenTool tool,bool portrait=false)
        {
            if(portrait)
            {
                game.SelectTool(GardenTool.Water);
                pointer.position=eye.WorldToScreenPoint(HarborWorld.Center(SecondRoot));
                yield return At(10.5f);
                pointer.position=eye.WorldToScreenPoint(HarborWorld.Center(SecondRoot));
                yield return null;
                bool hitsField=game.World.GroundPointer(pointer.position,out var ground);
                Require(hitsField && eye.pixelRect.Contains(pointer.position),"the conflicting cursor was outside the field");
                int cursorCell=game.World.GridAt(ground);
                var prompt=GameObject.Find("Action prompt");
                Require(prompt && prompt.GetComponentInChildren<Text>().text=="E  拔小萝卜" && game.FacingHarvestCell()==cell
                    && game.World.HandHarvestTarget==cell && cursorCell==SecondRoot && game.World.ToolTarget==cursorCell,
                    "the hand cue, crop prompt or watering cursor did not match its own root");
                if(checking)
                {
                    Vector2 Crown(int index)
                    {
                        var plant=game.World.PlantAt(index);
                        Require(plant && plant.gameObject.activeInHierarchy,"missing root in harvest comparison");
                        var bounds=plant.GetComponentInChildren<MeshRenderer>().bounds;
                        var point=eye.WorldToViewportPoint(bounds.center+Vector3.up*(bounds.extents.y*.5f));
                        Require(point.z>0 && point.x>.14f && point.x<.86f && point.y>.22f && point.y<.84f,
                            "a radish crown is outside the usable harvest frame");
                        return new Vector2(point.x*eye.pixelWidth,point.y*eye.pixelHeight);
                    }
                    float apart=Vector2.Distance(Crown(cell),Crown(SecondRoot));
                    int stock=game.State.Item("radish").produce;
                    Require(apart>100 && stock==0 && game.Tool==GardenTool.Water,"harvest aim is unreadable or the crop was already picked");
                    Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_HARVEST_AIM hand={game.World.HandHarvestTarget} tool={game.World.ToolTarget} pointer={cursorCell} selected={game.Tool} before={stock} crownGapPx={apart:F1} screen={eye.pixelWidth}x{eye.pixelHeight}"));
                }
                yield return Still("Slice-HarvestAim");
                yield return At(11f);
                Shot(HarborWorld.Center(cell)+new Vector3(-.27f,.84f,-.07f),new Vector3(.96f,.44f,-.29f),1.55f);
                Require(game.Interact() && game.Working && game.Tool==GardenTool.Water,
                    "E harvest used the wrong tool or changed the selected pocket");
                pointer.position=Offscreen;
            }
            else
            {
                game.SelectTool(tool);
                Require(game.BeginWork(cell),"cannot use "+tool+" on "+cell);
            }
            bool captured=false;
            while(game.Working)
            {
                if(portrait && !captured && game.RootPullProgress>=.66f && game.RootPullProgress<.81f)
                {
                    captured=true;
                    SettleShot();
                    yield return Still("Slice-Harvest");
                }
                yield return null;
            }
            if(portrait)
            {
                Require(captured && game.State.Item("radish").produce==1 && !game.State.plots[cell].wet
                    && !game.State.plots[SecondRoot].wet && game.Tool==GardenTool.Water,"E harvest did not lift one root without watering");
                Debug.Log($"SPROUT_HAND_HARVEST cell={cell} cursor={SecondRoot} selected=Water basket=1 watered=false");
            }
        }

        IEnumerator WaterRow()
        {
            game.SelectTool(GardenTool.Water);
            var cell=HarborWorld.Center(FirstRoot);
            // Keep the assisted pointer on the actual ground projection while the walking camera settles.
            pointer.position=eye.WorldToScreenPoint(cell);
            yield return null;
            pointer.Hold();
            double deadline=Elapsed+3;
            do
            {
                pointer.position=eye.WorldToScreenPoint(cell);
                yield return null;
                Require(Elapsed<deadline,"watering can failed to charge");
            } while(!game.ChargingWater || game.WaterCharge01<1f);
            int mask=(1<<FirstRoot)|(1<<SecondRoot);
            Require((game.WaterPreviewMask&mask)==mask,"water preview omitted a newly sown bed");
            yield return new WaitForSecondsRealtime(.9f);
            pointer.Release();
            yield return null;
            while(game.ChargingWater || game.Working)
            {
                Require(Elapsed<deadline+2,"watering release did not finish");
                yield return null;
            }
            pointer.position=Offscreen;
            Require(game.State.plots[FirstRoot].wet && game.State.plots[SecondRoot].wet,"the planted row stayed dry");
        }

        void RecordLighting(string stage)
        {
            if(!checking)return;
            var sun=RenderSettings.sun;
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_LIGHT stage={stage} mode={HarborSceneLooks.LightTreatment} look={HarborSceneLooks.Current.id} rain={game.World.RainVisible} intensity={sun.intensity:F4} shadow={sun.shadowStrength:F4}"));
        }

        IEnumerator Play()
        {
            var farm=game.State;
            Require(farm.day==28 && !farm.IsRainy && farm.TodayOrder?.id=="soup_cart" && farm.HasRowCan,"wrong opening farm");
            Require(!checking || (Screen.width==1600 && Screen.height==900),"use 1600x900 for the showcase check");
            var head=Array.Find(game.Player.GetComponentsInChildren<MeshFilter>(),part=>part.name=="FarmerHead");
            Require(head && head.sharedMesh,"the farmer has no head mesh");
            var springHead=head.sharedMesh;
            int startingCoins=farm.coins;
            string springBerry=game.World.PlantAt(EstablishedBerry)?.name;
            Require(springBerry=="StrawberryFlower" && farm.plots[EstablishedBerry].wet,"missing the watered spring strawberry");
            var planter = game.State.FindGarden(GardenCatalog.Planter, true);
            var frontPlanter=game.World.GardenPlant(planter);
            string springFlower=FarmCalendar.On(farm.day).FlowerPhase;
            Require(frontPlanter!=null && frontPlanter.Visible && frontPlanter.Visible.name==springFlower,
                "missing the spring planter");
            string openingLook=HarborSceneLooks.Current.id;
            Mark("spring");
            RecordLighting("spring");
            Shot(SeasonalFocus,ScenicAngle,4.95f);
            yield return At(3.2f);
            SettleShot();
            yield return Still("Slice-Spring");
            yield return At(4.1f);
            var chickenYard=game.World.ChickenYard;
            yield return Walk(chickenYard.Access+Vector3.right*.69f, sprint:true);
            Shot(chickenYard.Access + new Vector3(-1.63f,.56f,.13f),new(.53f,.88f,-1f),2.52f);
            SettleShot();
            Interact(ScreenPanel.Ranch);
            yield return At(6.55f);
            yield return Still("Slice-Ranch");
            yield return Press("照料小麦");
            Require(farm.HenCaredToday && farm.coins==startingCoins,"the sunny pasture visit missed its free care");
            yield return At(7.76f);
            game.Hud.Close();

            var first=HarborWorld.Center(FirstRoot);
            yield return Walk(first+new Vector3(-.70f,0,-.16f), sprint:true);
            game.Player.rotation=Quaternion.LookRotation(Vector3.ProjectOnPlane(first-game.Player.position,Vector3.up));
            var rowCenter=(first+HarborWorld.Center(SecondRoot))*.5f;
            Shot(rowCenter+new Vector3(-.18f,.57f,-.05f),new Vector3(.72f,.78f,-.82f),1.90f);
            yield return At(9.4f);
            yield return Work(FirstRoot,GardenTool.Pick,true);
            Require(farm.Item("radish").produce==1,"first radish did not enter the basket");
            Mark("first-root");
            yield return At(14.4f);

            var second=HarborWorld.Center(SecondRoot);
            yield return Walk(second+new Vector3(-.52f,0,-.49f));
            yield return At(16.9f);
            yield return Work(SecondRoot,GardenTool.Pick);
            var squash=HarborWorld.Center(Squash);
            yield return Walk(squash+new Vector3(.31f,0,-.66f));
            yield return At(21f);
            yield return Work(Squash,GardenTool.Pick);
            int harvestedRoots=farm.Item("radish").produce;
            Require(harvestedRoots==2 && farm.Item("pumpkin").produce==1,"incomplete harvest");
            Mark("harvest");
            yield return Walk(game.World.Kitchen+Vector3.back*.99f);
            Shot(game.World.Kitchen+Vector3.up*.9f,new(.40f,.58f,-1),2.55f);
            yield return At(28.2f);
            Interact(ScreenPanel.Kitchen);
            yield return At(33.2f);
            var soupButton=GameObject.Find("烹饪萝卜清汤");
            Require(soupButton && soupButton.GetComponentInChildren<Text>().text=="做委托菜",
                "the tracked order recipe had no distinct cook action");
            yield return Press("烹饪萝卜清汤");
            int cooked=farm.DishCount("radish_soup");
            Require(cooked==1 && farm.Item("radish").produce==0,"soup did not consume two radishes");
            game.Hud.Close();
            Shot(game.World.Kitchen+new Vector3(.05f,.86f,-.37f),new(1f,.56f,-.67f),1.56f);
            SettleShot();
            while(game.CookingSeconds<.48f)yield return null;
            yield return rendered; // Compare the hand and ladle after the late cooking pose.
            var ladle=game.World.CookMotion;
            float handGap=Vector3.Distance(game.CookingHand,ladle.Grip), scoopGap=Vector3.Distance(ladle.Scoop,ladle.Target);
            float rimClearance=HarborCookStudy.RimClearance(ladle);
            Require(ladle.Held && handGap<.005f && scoopGap<.060f && rimClearance>.018f,
                FormattableString.Invariant($"the ladle missed the pot: hand={handGap:F4} scoop={scoopGap:F4} rim={rimClearance:F4}"));
            if(checking)
                Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_COOKING handGapM={handGap:F4} scoopGapM={scoopGap:F4} rimClearanceM={rimClearance:F4} screen={Screen.width}x{Screen.height}"));
            yield return Still("Slice-Stirring");
            while(game.CookingSeconds<1.16f)yield return null;
            Shot(game.World.Serving.position+new Vector3(.27f,.06f,0),new(-.16f,1.12f,-.49f),1.44f);
            yield return At(35.7f);
            Require(game.World.Serving.gameObject.activeInHierarchy,"soup never appeared on the stove");
            yield return Still("Slice-Cooking");
            Mark("soup");
            yield return At(39f);

            yield return Walk(new Vector3(.36f,0,2.52f));
            yield return Walk(game.World.OrderBoardPosition+Vector3.back*.77f);
            var receiving=game.World.Receiving;
            Shot(receiving.Table.position+new Vector3(-.77f,.83f,.05f),new(-.76f,.84f,-.76f),1.76f);
            yield return At(45.7f);
            Interact(ScreenPanel.Orders);
            Require(farm.CanFillOrder && receiving.Count==0,"the ready order did not start with an empty table");
            yield return At(49f);
            SettleShot();
            yield return Still("Slice-ReceivingBefore");
            yield return At(50f);
            yield return Press("交付今日订单");
            int paid=farm.OrderPaymentToday;
            Require(farm.OrderDone && paid==33 && farm.coins==startingCoins+33
                && farm.DishCount("radish_soup")==0 && farm.Item("pumpkin").produce==0,"order payout or ingredients incorrect");
            Require(receiving.IsHandoffPlaying,"the delivery didn't start the tabletop handoff");
            Mark("paid");
            while(receiving.IsHandoffPlaying && !receiving.AtOffer)yield return null;
            Require(receiving.AtOffer,"the farmer never reached the offer pose");
            yield return Still("Slice-OfferGoods");
            while(receiving.IsHandoffPlaying && !receiving.AtCatch)yield return null;
            Require(receiving.AtCatch && receiving.PoseGap<.032f && receiving.IdleGap>.18f,
                "the receiving paw did not meet the delivered sample");
            var elbow=receiving.CheckElbowAtCatch();
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_ARU_CATCH idleGapM={receiving.IdleGap:F3} posedGapM={receiving.PoseGap:F3} plainElbowInside={elbow.plainInside} posedElbowInside={elbow.posedInside} screen={Screen.width}x{Screen.height}"));
            Require(!elbow.posedInside,"the receiving elbow clipped through the tabletop");
            yield return Still("Slice-AruCatch");
            double settleDeadline=Elapsed+2.3;
            yield return At(52f);
            while(receiving.IsHandoffPlaying && Elapsed<settleDeadline)yield return null;
            SettleShot();
            Require(!receiving.IsHandoffPlaying && receiving.CountOf("pumpkin")==1 && receiving.CountOf("radish_soup")==1,
                "the delivered pumpkin and soup did not settle on the table");
            yield return Still("Slice-Market");
            int breakfastDay=farm.day+1;
            yield return Press("记下明日订单");
            Require(farm.IsTrackingOrderOn(breakfastDay) && farm.TrackedOrder.id=="breakfast",
                "the breakfast order did not go into the basket");
            yield return At(53.3f);
            game.Hud.Close();
            yield return At(53.8f);
            SettleShot();
            Require(game.Hud.Panel==ScreenPanel.None && receiving.Count==2,"closing the receipt removed today's delivery");
            yield return Still("Slice-Receiving");

            yield return Walk(game.World.Shop+new Vector3(.22f,0,-.57f));
            // Frame the physical shelf and the farmer to the right of the market panel.
            var shelfFocus=game.World.SeedDisplay.position+new Vector3(-.56f,.22f,0);
            Shot(shelfFocus,new(.36f,.37f,-1),1.72f);
            yield return At(57.4f);
            Interact(ScreenPanel.Market);
            double shelfOpened=Elapsed;
            yield return At((float)shelfOpened+1.6f);
            int beforeSeeds=farm.coins;
            Require(beforeSeeds==37,"incorrect purse before choosing seeds");
            int visibleOffers=checking ? CheckSeedShelf(beforeSeeds) : 0;
            yield return Still("Slice-SeedOffers");
            yield return At((float)shelfOpened+3.6f);
            double shelfHeld=Elapsed-shelfOpened;
            yield return Press("选择袋数-strawberry");
            yield return At(64.2f);
            Require(farm.coins==beforeSeeds,"seed quote debited the purse before checkout");
            yield return Press("确认购买袋数");
            int bought=farm.Item("strawberry").seeds;
            Require(bought==2 && farm.coins==13 && beforeSeeds-farm.coins==24,"seed purchase did not debit 24");
            if(checking)Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_SEED_OFFERS rows={visibleOffers} held={shelfHeld:F2} walletBefore={beforeSeeds} paid={beforeSeeds-farm.coins} walletAfter={farm.coins} screen={Screen.width}x{Screen.height}"));
            Mark("bought");
            game.Hud.Close();

            yield return Walk(new Vector3(2.06f,0,-.55f));
            yield return Walk(second+Vector3.back*.76f);
            game.OpenFieldPanel(ScreenPanel.Bag);
            yield return At(72f);
            yield return Press("选用草莓种");
            yield return Work(SecondRoot,GardenTool.Seed);
            Require(game.SliceStage==MarketSliceStage.Replant,"the note skipped the second purchased seed");
            if(checking)
            {
                var strawberryStock=farm.Item("strawberry");
                strawberryStock.seeds--;
                try { Require(game.SliceStage==MarketSliceStage.Water,"one-bag players were asked to buy a second bag"); }
                finally { strawberryStock.seeds++; }
            }
            yield return Walk(first+Vector3.back*.76f);
            yield return At(76.8f);
            yield return Work(FirstRoot,GardenTool.Seed);
            int sown=game.SliceSownPlots().planted;
            Require(farm.Item("strawberry").seeds==0 && sown==2 && farm.plots[FirstRoot].crop=="strawberry"
                && farm.plots[SecondRoot].crop=="strawberry","seeds did not become field crops");
            yield return Walk(first+Vector3.left*.80f);
            game.Player.rotation=Quaternion.LookRotation(Vector3.right);
            yield return At(80.3f);
            Require(game.SliceStage==MarketSliceStage.Water,"the note did not ask for water after sowing");
            yield return WaterRow();
            Require(game.SliceStage==MarketSliceStage.Enjoy,"both watered beds did not finish the goal");
            if(checking)
            {
                // Model a short pour on just one plot without altering the saved route.
                var secondBed=farm.plots[SecondRoot];
                secondBed.wet=false;
                try
                {
                    Require(game.SliceStage==MarketSliceStage.Water,"one wet plot hid the remaining dry bed");
                    game.Hud.Refresh();
                    var note=GameObject.Find("早市便笺");
                    Require(note && Array.Exists(note.GetComponentsInChildren<Text>(),t=>t.text.Contains("长按")),
                        "one dry strawberry did not leave the water prompt visible");
                }
                finally { secondBed.wet=true;game.Hud.Refresh(); }
                Debug.Log("SPROUT_SLICE_HINTS firstSeed=Replant singleBag=Water bothSeeds=Water firstWet=Water bothWet=Enjoy orderRecipe=true");
            }
            var wateredProgress=game.SliceSownPlots();
            int watered=wateredProgress.planted-wateredProgress.dry;
            Mark("watered");

            var tree=game.World.FruitTreeTransform("south-bank");
            var approach=tree.position+new Vector3(-.84f,0,.60f);
            Vector3 startRun=game.Player.position;
            double startStep=Elapsed;
            yield return Walk(Vector3.Lerp(startRun,approach,.65f),sprint:true,trackSteps:true);
            float runDistance=Vector3.Distance(startRun,game.Player.position);
            Require(runDistance>4.4f && Elapsed-startStep<1.8f,"the orchard run did not use the normal sprint speed");
            yield return Walk(approach,trackSteps:true);
            yield return At(86.7f);
            Mark("run-walk-stop");
            Shot(tree.position+Vector3.up*1.27f,new(.59f,.50f,-1),2.6f);
            yield return At(88f);
            Debug.Log($"SPROUT_SHOWCASE_FOREGROUND available={game.World.Foreground.Enabled} candidates={game.World.Foreground.ActiveCount} screen={Screen.width}x{Screen.height}");

            var alongside=(tree.position+game.Player.position)*.5f + Vector3.up*1.14f;
            Shot(alongside,new(-.20f,.82f,-1f),1.92f);
            yield return At(89.3f);
            SettleShot();
            yield return Still("Slice-Orchard");
            yield return At(89.63f);
            Require(game.Interact(),"no interaction at the riverbank orchard");
            var basket=game.GatherBasket;
            while(game.Working && basket.Count==0)yield return null;
            double airborne=Elapsed+.17;
            while(game.Working && Elapsed<airborne)yield return null;
            Require(basket.Count==3 && basket.Landed<3 && basket.Visible,
                "the full orchard harvest never flew into the handheld basket");
            yield return Still("Slice-OrchardFalling");
            while(game.Working && basket.Landed<3)yield return null;
            Require(basket.Landed==3 && basket.DepartureGap<.018f,"not all fruit settled into the held basket");
            float separation=Mathf.Abs(eye.WorldToScreenPoint(tree.position).x-eye.WorldToScreenPoint(game.Player.position).x);
            Require(separation>100,"the orchard camera still overlaps the farmer and tree");
            Vector2 leftFruit=eye.WorldToScreenPoint(basket.FruitCenter(0));
            Vector2 rightFruit=eye.WorldToScreenPoint(basket.FruitCenter(1));
            Vector2 backFruit=eye.WorldToScreenPoint(basket.FruitCenter(2));
            float innerGap=Mathf.Min(Vector2.Distance(leftFruit,rightFruit),
                Vector2.Distance(backFruit,leftFruit),Vector2.Distance(backFruit,rightFruit));
            Require(innerGap>10f,"the caught fruit overlaps at the orchard camera");
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_GATHER count={basket.Count} landed={basket.Landed} originGapM={basket.DepartureGap:F4} separationPx={separation:F1} fruitGapPx={innerGap:F1} screen={Screen.width}x{Screen.height}"));
            yield return Still("Slice-OrchardBasket");
            while(game.Working)yield return null;
            int fruit=farm.Item("mandarin").produce;
            Require(fruit==3,"the basket did not receive the orchard's fruit");
            Mark("orchard");
            game.SelectTool(GardenTool.Pick);
            game.OpenFieldPanel(ScreenPanel.Bag);
            Require(game.Hud.Panel==ScreenPanel.Bag &&
                GameObject.Find("采购日期")?.GetComponent<Text>().text=="明日采购笺" &&
                GameObject.Find("采购备料")?.GetComponent<Text>().text=="可去灶台做蜜橘果酱" &&
                GameObject.Find("所缺-radish")?.GetComponent<Text>().text=="还差 2",
                "harvest did not update the breakfast slip in the basket");
            yield return At(92.3f);
            yield return Still("Slice-BreakfastPrep");
            game.Hud.Close();

            // Keep the route on the field side of the sign, with room for the farmer's capsule.
            float kitchenLane=game.World.OrderBoardPosition.x-.88f;
            yield return Walk(new Vector3(kitchenLane,0,-4.25f),sprint:true);
            yield return Walk(new Vector3(kitchenLane,0,2.36f),sprint:true);
            yield return Walk(game.World.Kitchen+Vector3.back*.99f,sprint:true);
            Shot(game.World.Kitchen+Vector3.up*.79f,new(.39f,.66f,-1),2.05f);
            Interact(ScreenPanel.Kitchen);
            var jamButton=GameObject.Find("烹饪蜜橘果酱");
            Require(jamButton && jamButton.GetComponentInChildren<Text>().text=="为明日备菜",
                "the kitchen did not identify the tracked breakfast recipe");
            yield return At(96.25f);
            yield return Press("烹饪蜜橘果酱");
            Require(farm.DishCount("mandarin_jam")==1 && farm.Item("mandarin").produce==fruit-2,
                "the orange harvest did not become a jar of jam");
            game.Hud.Close();
            Shot(game.World.Serving.position+new Vector3(.14f,.06f,0),new(-.22f,.94f,-.65f),1.08f);
            yield return At(98f);
            while(!game.World.Serving.gameObject.activeInHierarchy && Elapsed<98.85)yield return null;
            Require(game.World.Serving.gameObject.activeInHierarchy,
                FormattableString.Invariant($"tomorrow's jam never reached the countertop: elapsed={Elapsed:F2}, cook={game.CookingSeconds:F2}"));
            SettleShot();
            yield return Still("Slice-BreakfastJam");
            yield return At(99.1f);
            yield return Walk(new Vector3(-4.16f,0,1.48f));
            yield return Walk(new Vector3(-5.10f,0,.38f));
            Interact(ScreenPanel.Home);
            yield return At(103.95f);
            Require(farm.RainTomorrow,"summer forecast should promise rain");
            yield return Still("Slice-Forecast");
            yield return Press("休息到明天");
            Require(game.Resting && farm.day==28,"rest must begin on the spring evening");
            while (farm.day==28) yield return null;
            var dawnDate=GameObject.Find("Dawn date");
            Require(dawnDate && dawnDate.GetComponent<Text>().text=="夏日 01","summer date was not shown during the transition");
            yield return Still("Slice-DawnDate");
            while (game.Resting) yield return null;
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_DAWN from=28 to={farm.day} title=true elapsed={Elapsed:F2} screen={Screen.width}x{Screen.height}"));
            Require(farm.day==29 && farm.IsRainy && game.World.RainVisible && farm.plots[FirstRoot].nights==1 &&
                farm.plots[SecondRoot].nights==1 && farm.coins==startingCoins+9,"the summer morning did not preserve yesterday's work");
            Require(head.sharedMesh!=springHead && head.sharedMesh.name=="FarmerRainHead",
                "the summer morning did not equip the rain hat");
            Debug.Log($"SPROUT_SHOWCASE_RAINWEAR spring={springHead.name} summer={head.sharedMesh.name} slots={head.sharedMesh.subMeshCount}");
            Require(receiving.Count==0,"spring's delivery remained on the table in summer");
            Require(farm.IsTrackingOrderOn(farm.day) && farm.TrackedOrder.id=="breakfast" && farm.DishCount("mandarin_jam")==1
                && farm.Item("mandarin").produce==1 && Array.Exists(farm.TrackedOrder.needs,
                    line=>line.id=="mandarin_jam" && farm.MissingForOrderLine(line)==0),
                "tomorrow's order or its jam did not survive dawn");
            Debug.Log($"SPROUT_SHOWCASE_BREAKFAST picked={fruit} jam={farm.DishCount("mandarin_jam")} left={farm.Item("mandarin").produce} pinnedDay={breakfastDay} activeDay={farm.day} screen={Screen.width}x{Screen.height}");
            Debug.Log($"SPROUT_SHOWCASE_RECEIVING before=0 pumpkin=1 soup=1 receiptClosed=true dawn=0 screen={Screen.width}x{Screen.height}");
            var summerFlower=FarmCalendar.On(farm.day).FlowerPhase;
            Require(game.World.GardenPlant(planter)==frontPlanter && frontPlanter.Visible.name==summerFlower &&
                summerFlower!=springFlower,"the same planter did not flower at the change of season");
            Debug.Log($"SPROUT_SHOWCASE_BLOOMS spring={springFlower} summer={summerFlower} samePlanter=True screen={Screen.width}x{Screen.height}");
            Require(farm.NestEggs==1 && chickenYard.VisibleEggs==1 && !farm.HenCaredToday,
                "the hen did not leave an egg in the nest at dawn");
            Debug.Log("SPROUT_SHOWCASE_RANCH pasture=true nest=1 freshCare=false");
            Mark("summer-rain");
            RecordLighting("summer-rain");
            const int sownBeds=(1<<FirstRoot)|(1<<SecondRoot);
            Require((game.World.Sprouts.Pending&sownBeds)==sownBeds,"the two new sprouts were not queued at dawn");
            var wetPath=game.World.TrailWater;
            var puddle=wetPath.Center("cottage");
            int contactsBefore=wetPath.StepCount;
            yield return Walk(puddle+Vector3.back*.23f);
            Require(wetPath.Raining && wetPath.StepCount>contactsBefore,"the walk past the cottage never disturbed the puddle");
            Shot((game.Player.position+puddle)*.5f+Vector3.up*.41f,new(.65f,.96f,-1f),1.55f);
            SettleShot();
            while(Time.time-wetPath.LastContactTime<.12f)yield return null;
            float stepAge=Time.time-wetPath.LastContactTime;
            Require(stepAge<HarborTrailWater.ContactLifetime,"the camera missed the boot's ripple");
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_TRAIL steps={wetPath.StepCount-contactsBefore} lastAge={stepAge:F3} screen={Screen.width}x{Screen.height}"));
            yield return Still("Slice-TrailStep");
            yield return Walk(new Vector3(-4.06f,0,-.55f));
            yield return Walk(first+Vector3.left*.80f);
            game.SelectTool(GardenTool.Water);
            Shot(rowCenter+new Vector3(-.16f,.30f,-.04f),new Vector3(.36f,.78f,-1f),1.60f);
            SettleShot();
            yield return At(108.15f);
            Require((game.World.Sprouts.Finished&sownBeds)==sownBeds,"the two sprouts did not unfold when approached");
            Debug.Log($"SPROUT_SHOWCASE_SPROUTS queued=2 opened=2 wet=true screen={Screen.width}x{Screen.height}");
            var youngBerry=game.World.PlantAt(EstablishedBerry);
            Require(youngBerry && youngBerry.name=="StrawberryYoung" && farm.plots[EstablishedBerry].nights==3
                && !farm.Ripe(farm.plots[EstablishedBerry]),"the flowering strawberry did not set green fruit");
            var fruitView=eye.WorldToViewportPoint(youngBerry.GetComponentInChildren<MeshRenderer>().bounds.center);
            Require(fruitView.z>0f && fruitView.x>.04f && fruitView.x<.96f && fruitView.y>.16f && fruitView.y<.96f,
                "the green berry was out of the sprout shot");
            if(checking)
            {
                int totalBerries=Array.FindAll(farm.plots,bed=>bed.crop=="strawberry").Length;
                Debug.Log($"SPROUT_SHOWCASE_BERRY before={springBerry} after={youngBerry.name} wetNights=3 totalBeds={totalBerries} planted={sown} watered={watered} visible=true");
            }
            yield return Still("Slice-Sprouts");
            Shot(new Vector3(8.75f,0,1.1f),new Vector3(0,12,-15),3.65f);
            SettleShot();
            yield return At(109.15f);
            yield return Still("Slice-RainBank");
            yield return At(109.5f);
            Shot(SeasonalFocus,ScenicAngle,4.95f);
            SettleShot();
            yield return At(110.6f);
            yield return Still("Slice-Summer");
            yield return At(110.9f);
            Require(HarborSceneLooks.Current.id==openingLook,"the morning style changed during the route");
            string closingLook=openingLook=="storybook" ? "wuthering" : "storybook";
            yield return Press("画风");
            Require(game.Hud.Panel==ScreenPanel.SceneLooks,"the look menu did not open");
            yield return At(111.95f);
            yield return Press("画风-"+closingLook);
            Require(HarborSceneLooks.Current.id==closingLook,"the look menu did not change the actual scene");
            yield return At(112.85f);
            game.Hud.Close();
            SettleShot();
            yield return At(113.24f);
            yield return Still("Slice-Storybook");
            RecordLighting(closingLook+"-rain");
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_LOOK from={openingLook} to={HarborSceneLooks.Current.id} menuClosed={game.Hud.Panel==ScreenPanel.None} elapsed={Elapsed:F2}"));

            yield return Walk(chickenYard.Access+Vector3.right*.67f, sprint:true);
            Shot(Vector3.Lerp(chickenYard.ViewCenter,chickenYard.NestCenter,.35f)+Vector3.left*.39f,
                new(.59f,.80f,-1f),1.98f);
            SettleShot();
            Interact(ScreenPanel.Ranch);
            var nestOnScreen=eye.WorldToViewportPoint(chickenYard.NestCenter);
            Require(nestOnScreen.z>0f && nestOnScreen.x>.44f && nestOnScreen.x<.88f &&
                nestOnScreen.y>.12f && nestOnScreen.y<.88f,"the tray was behind the ranch card or outside the shot");
            int eggsInBasket=farm.Item(RanchCatalog.Current.egg.id).produce;
            int walletAtNest=farm.coins;
            yield return At(115.25f);
            yield return Still("Slice-FirstEgg");
            yield return Press("收鸡蛋");
            Require(farm.Item(RanchCatalog.Current.egg.id).produce==eggsInBasket+1 &&
                farm.NestEggs==0 && chickenYard.VisibleEggs==0 && farm.coins==walletAtNest && !farm.HenCaredToday,
                "the egg was not collected independently of paying for rain feed");
            yield return At(116.35f);
            yield return Still("Slice-EggInBasket");
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_EGG collected=1 emptyNest=True rainFeedOptional=True elapsed={Elapsed:F2} x={nestOnScreen.x:F3} y={nestOnScreen.y:F3}"));
            yield return At(117.7f);
            game.Hud.Close();
            framed=false;
            yield return At(PlaySeconds);
            Require(!checking || Elapsed<123,"presentation overran its two-minute cut");
            Debug.Log(FormattableString.Invariant($"SPROUT_SHOWCASE_VERIFIED elapsed={Elapsed:F2} radishes={harvestedRoots} soup={cooked} payout={paid} bags={bought} sown={sown} watered={watered} summerRain={game.World.RainVisible} wetNights={farm.plots[FirstRoot].nights} coins={farm.coins} screen={Screen.width}x{Screen.height}"));
        }
    }
}
