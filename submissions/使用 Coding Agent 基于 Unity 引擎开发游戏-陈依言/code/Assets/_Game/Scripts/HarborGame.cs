using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.EventSystems;

namespace SproutHarbor
{
    public sealed partial class HarborGame : MonoBehaviour
    {
        public FarmState State {get;private set;}
        public GardenTool Tool {get;private set;}
        public Crop Seed {get;private set;}
        internal HarborWorld World {get;private set;}
        internal HarborHUD Hud {get;private set;}
        internal Transform Player {get;private set;}
        internal bool Working => actionTime >= 0f || CatchingInsect;
        internal bool Resting => restTransition != null;
        Coroutine restTransition;
        FarmSave save; CharacterController controller; FarmerRig rig;
        int hover=-1,locked=-1;
        float actionTime=-1,walkSpeed,saveClock; bool applied,movedOnGround;
        GardenTool actionTool; Crop actionSeed;
        int actionCells, waterAnchor = -1;
        Vector2Int waterDirection;
        bool waterFromMouse;
        float waterPressedAt;
        internal const float WaterChargeSeconds = .48f;
        internal bool ChargingWater => waterAnchor >= 0;
        internal const float FarmerRadius = .24f;
        internal float WaterCharge01 => ChargingWater ? Mathf.Clamp01((Time.unscaledTime - waterPressedAt) / WaterChargeSeconds) : 0f;
        internal int WaterPreviewMask { get; private set; }
        internal int PouringCells => actionTime >= 0 && pickingTree==null && actionTool==GardenTool.Water ? actionCells : 0;
        internal bool PlacingSprinkler { get; private set; }
        bool Placing => PlacingGarden || PlacingSprinkler;
        PointerEventData uiPointer;
        readonly List<RaycastResult> uiHits = new();
        OrchardTree hintTree;
        int hintCount=-1, hintNights=-1, hintBag=-1;
        string treeHint, cropHint, cropStatus, cropStageLabel;
        Crop inspectedCrop, handHintCrop;
        string handHarvestHint;
        (int cell, Plot plant, Crop crop) removal;
        internal Crop RemovalCrop => removal.crop;
        string servingRecipeId;
        double servingSince;
        Vector3 cookStand;
        bool cookGesture;
        string lookPreferenceKey;
        bool isolatedRun;
        internal Vector2? RouteInput { get; set; }
        internal bool RouteSprint { get; set; }
        BaseInput showcaseInput;
        internal bool ShowcaseOwnsInput => showcaseInput;
        internal Vector3? ShowcaseDestination { get; set; }
        readonly Puff[] puffs=new Puff[12];
        Mesh cubePuff,waterDrop,soilClod;
        bool wateringSplash;
        struct Puff
        {
            public Transform transform;
            public MeshFilter filter;
            public MeshRenderer renderer;
            public Vector3 velocity, size;
            public float life;
        }
        const float ActionDuration=.44f, Reach=2.02f;
        internal static string Arg(string key)
        {
            var a=Environment.GetCommandLineArgs();int i=Array.IndexOf(a,key);return i>=0&&i+1<a.Length?a[i+1]:null;
        }
        internal static bool Flag(string key)=>Array.IndexOf(Environment.GetCommandLineArgs(),key)>=0;
        const string StylizedPreference = "harbor.stylized";
        const string ForegroundFadePreference = "harbor.foreground-fade";
        const string LightTreatmentPreference = "harbor.light-treatment";
        const HarborLightTreatment DefaultLightTreatment = HarborLightTreatment.Spec;

        void Awake()
        {
            Application.targetFrameRate=60;QualitySettings.vSyncCount=0;
            bool lineStudy=Flag("-harbor-character-line-study");
            bool edgeStudy=Flag("-harbor-edge-study");
            bool portraitStudy=Flag("-harbor-portrait-study");
            bool gradeStudy=Flag("-harbor-grade-study");
            bool shelterStudy=Flag("-harbor-shelter-study");
            bool workshopStudy=Flag("-harbor-workshop-study");
            bool mistStudy=Flag("-harbor-mist-study");
            bool terrainStudy=Flag("-harbor-terrain-study");
            bool meadowStudy=Flag("-harbor-meadow-study");
            bool shoreStudy=Flag("-harbor-shore-study");
            bool ambientOcclusionStudy=Flag("-harbor-ao-study");
            bool glazeStudy=Flag("-harbor-glaze-study");
            bool dayNightStudy=Flag("-harbor-day-night-study");
            bool practicalStudy=Flag("-harbor-night-light-study");
            bool glowStudy=Flag("-harbor-glow-study");
            bool groveStudy=Flag("-harbor-grove-study");
            bool bankStudy=Flag("-harbor-bank-study");
            bool fishingStudy=Flag("-harbor-fishing-study");
            bool riverLandingStudy=Flag("-harbor-river-landing-study");
            bool lightStudy=glowStudy || riverLandingStudy || gradeStudy || fishingStudy || bankStudy || groveStudy || practicalStudy || dayNightStudy || glazeStudy || ambientOcclusionStudy || shoreStudy || meadowStudy || terrainStudy || lineStudy || edgeStudy || portraitStudy || shelterStudy || workshopStudy || mistStudy || Flag("-harbor-light-study") || Flag("-harbor-planet-look-study") || Flag("-harbor-ground-study");
            bool cookStudy=Flag("-harbor-cook-study");
            bool flowerStudy=Flag("-harbor-flower-study");
            bool ranchCheck=Flag("-harbor-ranch-check");
            bool aquariumCheck=Flag("-harbor-aquarium-check");
            bool renderDefaultCheck=Flag("-harbor-render-defaults-check");
            bool winterCheck=Flag("-harbor-winter-check");
            bool audioCheck=Flag("-harbor-audio-check");
            bool cottageCheck=Flag("-harbor-cottage-check");
            bool windowCheck=Flag("-harbor-window-check");
            bool insectCheck=Flag("-harbor-insect-check");
            bool winterPreview=Flag("-harbor-winter-preview");
            bool gardenCheck=Flag("-harbor-garden-check");
            bool workshopCheck=Flag("-harbor-workshop-check");
            bool residentCheck=Flag("-harbor-resident-check");
            bool pastureCheck=Flag("-harbor-pasture-check");
            bool wardrobeCheck=Flag("-harbor-wardrobe-check");
            bool rainwearCheck=Flag("-harbor-rainwear-check");
            bool clothingCheck=wardrobeCheck || rainwearCheck;
            bool featuredValidation=renderDefaultCheck||winterCheck||audioCheck||cottageCheck||windowCheck||insectCheck||clothingCheck||gardenCheck||workshopCheck||residentCheck||pastureCheck;
            bool validation=featuredValidation||aquariumCheck||ranchCheck||flowerStudy||cookStudy||lightStudy||Flag("-harbor-check")||Flag("-harbor-water-study")||Flag("-harbor-soil-study")||Flag("-harbor-canopy-study")||Flag("-harbor-fruit-study")||Flag("-harbor-look-study")||Flag("-harbor-look-pref-check")||Flag("-harbor-coast-study");
            bool showcase=Flag("-harbor-showcase") || Flag("-harbor-slice-check") || Flag("-harbor-handoff-study");
            bool choiceCheck=Flag("-harbor-slice-choices-check");
            bool harvestCheck=Flag("-harbor-harvest-focus-check");
            IsMarketSlice=winterPreview || glowStudy || showcase || clothingCheck || choiceCheck || harvestCheck || ranchCheck || lineStudy || edgeStudy || portraitStudy || gradeStudy || shelterStudy || workshopStudy || mistStudy || terrainStudy || meadowStudy || shoreStudy || ambientOcclusionStudy || glazeStudy || dayNightStudy || practicalStudy || groveStudy || bankStudy || fishingStudy || riverLandingStudy || Flag("-harbor-slice");
            isolatedRun=validation || IsMarketSlice;
            ConfigureGarden();
            string studyKey=Arg("-harbor-look-pref");
            lookPreferenceKey=IsMarketSlice ? null : validation
                ? (string.IsNullOrEmpty(studyKey) ? null : "harbor.test-look."+studyKey) : "harbor.scene-look";
            if(validation || showcase || choiceCheck || harvestCheck)Application.runInBackground=true;
            var catalog=JsonUtility.FromJson<CropCatalog>(Resources.Load<TextAsset>("CropCatalog").text);
            if(IsMarketSlice)
            {
                save=new FarmSave(null);
                State=CreateMarketSlice(catalog.crops);
                if (winterPreview) State.day = FarmCalendar.FirstDayOfWinter + 2;
                save.Write(State);
                Tool=GardenTool.Pick;
            }
            else
            {
                string file=Arg("-harbor-save")??Path.Combine(Application.persistentDataPath,"farm.json");
                if(validation && Arg("-harbor-save")==null)file=Path.Combine(Application.temporaryCachePath,"harbor-check",Guid.NewGuid().ToString("N"),"farm.json");
                save=new FarmSave(file);State=save.Read(catalog.crops);
            }
            Seed=State.fieldCrops[0];
            World=new HarborWorld(transform,State.trees,IsMarketSlice || featuredValidation ? HarborOrchard.DefaultMode : null);
            if (validation)
            {
                World.Sound.SetEffects(audioCheck || cottageCheck || insectCheck, remember: false);
                World.Sound.SetAmbience(audioCheck, remember: false);
            }
            World.Insects.Select(Arg("-harbor-insect-flight") == "vibe");
            if (Flag("-harbor-canopy-study"))
                World.Orchard.SetGroveMode(GroveMode.Original);
            else if (Enum.TryParse(Arg("-harbor-grove"), true, out GroveMode grove) && Enum.IsDefined(typeof(GroveMode), grove))
                World.Orchard.SetGroveMode(grove);
            World.Bank.Select(Arg("-harbor-bank") switch
            {
                "original" => BankMode.Original,
                "vibe" => BankMode.Vibe,
                "spec" => BankMode.Spec,
                _ => Flag("-harbor-water-study") ? BankMode.Original : BankMode.Spec
            });
            ConfigureFishing();
            if(IsMarketSlice)World.SetZoom(sliceLayout.zoom);
            HarborSceneLooks.Initialize(World.View, RenderSettings.sun, World.PracticalLights);
            string saved=IsMarketSlice ? (Arg("-harbor-slice-look") ?? (winterPreview ? "storybook" : sliceLayout.look))
                : lookPreferenceKey==null ? "storybook" : PlayerPrefs.GetString(lookPreferenceKey,"storybook");
            if(!HarborSceneLooks.Apply(saved))HarborSceneLooks.Apply("storybook");
            var treatment=IsMarketSlice || featuredValidation ? DefaultLightTreatment : validation
                ? HarborLightTreatment.Original : (HarborLightTreatment)PlayerPrefs.GetInt(LightTreatmentPreference,(int)DefaultLightTreatment);
            if(!Enum.IsDefined(typeof(HarborLightTreatment),treatment))treatment=DefaultLightTreatment;
            if(Enum.TryParse(Arg("-harbor-lighting"),true,out HarborLightTreatment requested)
                && Enum.IsDefined(typeof(HarborLightTreatment),requested))treatment=requested;
            HarborSceneLooks.SetLightTreatment(treatment);
            HarborLighting.Apply(isolatedRun||PlayerPrefs.GetInt(StylizedPreference,1)!=0);
            Player=new GameObject("Farmer motor").transform;Player.SetParent(transform);
            World.Foreground.Bind(this,isolatedRun || PlayerPrefs.GetInt(ForegroundFadePreference,1)!=0);
            controller=Player.gameObject.AddComponent<CharacterController>();controller.height=1.59f;controller.radius=FarmerRadius;controller.center=Vector3.up*.80f;controller.stepOffset=.23f;
            rig=new FarmerRig(World,Player,this);

            waterDrop=MakeWaterDrop();
            for (int i=0; i<puffs.Length; i++)
            {
                var part=World.Block("Work feedback",Vector3.zero,Vector3.one,"eee2bd");
                part.SetActive(false);
                puffs[i]=new Puff { transform=part.transform, filter=part.GetComponent<MeshFilter>(), renderer=part.GetComponent<MeshRenderer>() };
            }
            cubePuff=puffs[0].filter.sharedMesh;
            World.Refresh(State);
            RestoreHomePosition();
            Player.rotation=IsMarketSlice ? Quaternion.LookRotation(Flat(HarborWorld.Center(sliceLayout.ripeRadishes[0])-Player.position))
                : InsideCottage ? Quaternion.identity : Quaternion.Euler(0,155,0);
            rig.Tick(InsideCottage ? GardenTool.Pick : Tool,0,-1,0);
            bool baselineRendering=validation && !showcase && !featuredValidation;
            InitializeAmbientOcclusion();
            InitializeEdgeStability();
            ApplyRenderingFeatures(baselineRendering);
            Hud=new HarborHUD(this);
            ConfigureDayNight(!dayNightStudy && !renderDefaultCheck && (validation || showcase || choiceCheck || harvestCheck));
            if(showcase)gameObject.AddComponent<HarborShowcase>();
            else if(windowCheck || insectCheck || cottageCheck || audioCheck || winterCheck || pastureCheck || residentCheck || workshopCheck || gardenCheck || clothingCheck || choiceCheck || harvestCheck || ranchCheck || aquariumCheck || Flag("-harbor-check"))gameObject.AddComponent<HarborAcceptance>();
            else if(Flag("-harbor-water-study"))gameObject.AddComponent<HarborWaterStudy>();
            else if(lightStudy)gameObject.AddComponent<HarborLightStudy>();
            else if(cookStudy)gameObject.AddComponent<HarborCookStudy>();
            else if(flowerStudy)gameObject.AddComponent<HarborFlowerStudy>();
        }
        internal void Warp(Vector3 p)
        {
            CancelInsectNet();
            CancelFishing();
            CancelWaterCharge();
            EndRootPull();
            EndGather();
            FinishCookGesture();
            World.TrailWater.ClearContacts();
            p = InsideCottage ? World.Cottage.Clamp(p)
                : new Vector3(Mathf.Clamp(p.x,-10,8),0,Mathf.Clamp(p.z,-8.6f,7.8f));
            p.y = .025f;
            controller.enabled=false;Player.position=p;controller.enabled=true;
            rig.ResetGait();
            movedOnGround=false;
            World.Frame(Player.position,true,fishingTarget: FishingCameraTarget);
        }
        internal bool Reachable(int i)=>i>=0&&Vector3.Distance(Flat(Player.position),HarborWorld.Center(i))<=Reach;
        static Vector3 Flat(Vector3 v)=>new(v.x,0,v.z);
        internal void SetStudyGait(bool legacy)
        {
            rig.StudyLegacyGait=legacy;
            rig.ResetGait();
        }
        internal void TickStudyGait(float dt)=>rig.Tick(Tool,walkSpeed,-1,dt);
        internal Vector3 StudySole(bool left)=>rig.StudySole(left);
        internal bool StudyStance(bool left)=>rig.StudyStance(left);

        Vector3 MovementDirection(Vector2 input)
        {
            Vector3 f=Flat(World.View.transform.forward).normalized,r=Flat(World.View.transform.right).normalized;
            return Vector3.ClampMagnitude(r*input.x+f*input.y,1);
        }

        internal void Step(Vector2 input,bool run,float dt)=>MoveFarmer(MovementDirection(input),run,dt);

        static float MoveSpeed(bool sprint) => sprint?4.9f:3.05f;

        internal void SetShowcaseControl(BaseInput input)
        {
            showcaseInput=input;
            if(input)return;
            ShowcaseDestination=null;
            RouteSprint=false;
            CancelWaterCharge();
        }

        Vector3 ReadMove(float dt,out bool sprint)
        {
            if(ShowcaseOwnsInput)
            {
                sprint=RouteSprint;
                if(!ShowcaseDestination.HasValue)return Vector3.zero;
                var delta=Flat(ShowcaseDestination.Value-Player.position);
                return Vector3.ClampMagnitude(delta/Mathf.Max(.001f,MoveSpeed(sprint)*dt),sprint?1f:.82f);
            }
            sprint=RouteInput.HasValue?RouteSprint:Input.GetKey(KeyCode.LeftShift);
            return MovementDirection(RouteInput??new Vector2(Input.GetAxisRaw("Horizontal"),Input.GetAxisRaw("Vertical")));
        }

        void MoveFarmer(Vector3 move,bool run,float dt)
        {
            walkSpeed=move.magnitude*(run?1f:.7f);
            if(!ChargingWater && move.sqrMagnitude>.008f){var rot=Quaternion.LookRotation(move);Player.rotation=Quaternion.RotateTowards(Player.rotation,rot,720*dt);}
            var desired=move*(MoveSpeed(run)*dt);
            Vector3 next = Player.position + desired;
            next = InsideCottage ? World.Cottage.Clamp(next)
                : new Vector3(Mathf.Clamp(next.x, -10.1f, 7.47f), next.y, Mathf.Clamp(next.z, -8.1f, 7.9f));
            desired = next - Player.position;
            Vector3 before=Player.position;
            controller.Move(desired+Vector3.down*(3f*dt));
            var travel=Flat(Player.position-before);
            rig.SetMotorTravel(travel);
            movedOnGround=travel.sqrMagnitude>.000001f;
        }
        bool LiveKeyDown(KeyCode key) => !ShowcaseOwnsInput && Input.GetKeyDown(key);

        void Update()
        {
            if (Resting) return;
            float dt=Mathf.Min(.06f,Time.deltaTime);
            if(!RouteInput.HasValue && LiveKeyDown(KeyCode.F4))CycleSceneLook();
            if(!RouteInput.HasValue && LiveKeyDown(KeyCode.F3))
            {
                World.Orchard.SetMode((World.Orchard.Mode+1)%HarborOrchard.Labels.Length);
                if(!isolatedRun)PlayerPrefs.SetInt(HarborOrchard.ModePreference,World.Orchard.Mode);
                Hud.Toast(HarborOrchard.Labels[World.Orchard.Mode]);
            }
            if(!RouteInput.HasValue && LiveKeyDown(KeyCode.F2)){
                HarborLighting.Apply(!HarborLighting.Stylized);
                if(!isolatedRun)PlayerPrefs.SetInt(StylizedPreference,HarborLighting.Stylized?1:0);
                if(Hud.Panel==ScreenPanel.SceneLooks)Hud.Open(ScreenPanel.SceneLooks);
                Hud.Toast(HarborLighting.Stylized?"绘本光照":"自然光照");
            }
            if(Hud.Panel!=ScreenPanel.None){
                CancelFishing();
                CancelWaterCharge();
                Hud.ResizeSheetIfNeeded();
                if (LiveKeyDown(KeyCode.Escape) || LiveKeyDown(KeyCode.B)) Hud.Back();
                if (Hud.Panel == ScreenPanel.Wardrobe) TickWardrobe(dt);
                rig.Tick(InsideCottage || Hud.Panel is ScreenPanel.Ranch or ScreenPanel.Pasture or ScreenPanel.Wardrobe ? GardenTool.Pick : Tool,0,-1,dt);
                if(Hud.Panel==ScreenPanel.Orders)
                {
                    rig.OfferMarketGoods(World.Receiving.Table.position+Vector3.up*.98f,World.Receiving.OfferLift);
                    World.Receiving.Tick(dt,rig.HandoffPoint);
                }
                else World.Receiving.Tick(dt);
                World.Target(-1,false);World.SetHandHarvestTarget(-1);
                TickPuffs(dt);return;
            }
            if (AdvanceFarmClock(dt)) { CancelFishing(); return; }
            if(!ShowcaseOwnsInput && !RouteInput.HasValue && Input.mouseScrollDelta.y!=0)World.Zoom(Input.mouseScrollDelta.y);
            World.Receiving.Tick(dt);
            if(TryOpenBagFromKey(Input.GetKeyDown(KeyCode.B))) { CancelFishing(); return; }
            if(!Working && !InsideCottage){
                if(LiveKeyDown(KeyCode.Alpha1))SelectTool(GardenTool.Hoe);
                if(LiveKeyDown(KeyCode.Alpha2))SelectTool(GardenTool.Seed);
                if(LiveKeyDown(KeyCode.Alpha3))SelectTool(GardenTool.Water);
                if(LiveKeyDown(KeyCode.Alpha4))SelectTool(GardenTool.Pick);
                if(LiveKeyDown(KeyCode.Alpha5))SelectTool(GardenTool.Fish);
            }
            var move=ReadMove(dt,out bool sprint);
            if (fishing != null)
            {
                if (LiveKeyDown(KeyCode.Escape)) CancelFishing();
                else if (fishing.Phase == FishingPhase.Reeling) move = Vector3.zero;
                else if (move.sqrMagnitude > .001f) CancelFishing();
            }
            YieldHarvestToMovement(move);
            if(!approachingRoot)
                MoveFarmer(Working?Vector3.zero:move,sprint,dt);
            World.Insects.Tick(State, Player.position, sprint && movedOnGround, InsideCottage, dt);
            World.Sprouts.Tick(Player.position,dt);
            var events=EventSystem.current;
            var pointer=showcaseInput;
            if(!pointer && events && events.currentInputModule)pointer=events.currentInputModule.input;
            Vector2 screen=pointer ? pointer.mousePosition : (Vector2)Input.mousePosition;
            bool clicked=pointer ? pointer.GetMouseButtonDown(0) : Input.GetMouseButtonDown(0);
            bool overGround=World.GroundPointer(screen,out var ground) && World.View.pixelRect.Contains(screen);
            bool onUi=events && events.IsPointerOverGameObject();
            bool released=pointer ? pointer.GetMouseButtonUp(0) : Input.GetMouseButtonUp(0);
            bool confirmKey=LiveKeyDown(KeyCode.Space);
            bool spaceReleased=!ShowcaseOwnsInput && Input.GetKeyUp(KeyCode.Space);
            bool usingRowCan=Tool==GardenTool.Water && State.HasRowCan;
            bool usingRod=Tool==GardenTool.Fish;
            if(events && ((PlacingSprinkler && (clicked || confirmKey)) || (usingRowCan && (clicked || released)) ||
                ((usingRod || PlacingGarden) && clicked)))
                onUi=HitsUI(events,screen);
            hover=onUi || !overGround ? -1 : World.GridAt(ground);
            if (PlacingGarden)
            {
                if (LiveKeyDown(KeyCode.Escape) || LiveKeyDown(KeyCode.B)) CancelPlace();
                else
                {
                    if (LiveKeyDown(KeyCode.R)) RotateGarden();
                    if (LiveKeyDown(KeyCode.G)) ToggleGardenAlignment();
                    bool valid = AimGarden(ground, overGround && !onUi);
                    if (clicked && overGround && !onUi)
                    {
                        if (valid) CommitGardenPlacement();
                        else Hud.Toast("这里摆不下");
                    }
                }
            }else if(PlacingSprinkler){
                AimSprinkler(hover);
                if(LiveKeyDown(KeyCode.Escape) || LiveKeyDown(KeyCode.B))CancelPlace();
                else if((clicked || confirmKey) && hover>=0)PlaceSprinkler(hover);
            }else if(InsideCottage){
                if(LiveKeyDown(KeyCode.E))Interact();
            }else if(ChargingWater){
                bool releaseCharge=waterFromMouse ? released : spaceReleased;
                bool held=waterFromMouse ? (pointer ? pointer.GetMouseButton(0) : Input.GetMouseButton(0)) : !ShowcaseOwnsInput && Input.GetKey(KeyCode.Space);
                if(LiveKeyDown(KeyCode.Escape) || !Reachable(waterAnchor) || (!held && !releaseCharge)
                    || (waterFromMouse && releaseCharge && (onUi || !World.View.pixelRect.Contains(screen))))
                    CancelWaterCharge();
                else
                {
                    UpdateWaterPreview();
                    if(releaseCharge)ReleaseWaterCharge();
                }
            }else if(!Working && !(LiveKeyDown(KeyCode.F) && TryNetInsect())){
                if(LiveKeyDown(KeyCode.E))Interact();
                else if(usingRod)
                {
                    if (confirmKey || (clicked && !onUi && World.View.pixelRect.Contains(screen))) TryFishing();
                }
                else if(clicked && !onUi && hover>=0)UseTool(hover,true,released);
                else if(confirmKey)
                {
                    int cell=Reachable(hover)?hover:World.GridAt(Player.position+Player.forward*.8f);
                    UseTool(cell,false,spaceReleased);
                }
            }
            if(CatchingInsect)TickInsectNet(dt);
            else if(pickingTree!=null)TickGather(dt);
            else if(pullCrop!=null)TickRootPull(dt);
            else if(Working){
                actionTime+=dt;float unit=Mathf.Clamp01(actionTime/ActionDuration);
                if(!applied && unit>=.53f)
                {
                    applied=true;
                    ApplyWork();
                }
                rig.Tick(actionTool,0,unit,dt);if(unit>=1){actionTime=-1;locked=-1;}
            }else rig.Tick(InsideCottage ? GardenTool.Pick : Tool,walkSpeed,-1,dt);
            TickFishing(dt);
            RefreshFieldFeedback();
            TickPuffs(dt);
            Vector3 toPlayer=Flat(Player.position-World.Aru.position);
            if(!World.Receiving.IsHandoffPlaying && toPlayer.sqrMagnitude<8 && toPlayer.sqrMagnitude>.01f)
                World.Aru.rotation=Quaternion.RotateTowards(World.Aru.rotation,Quaternion.LookRotation(toPlayer),90*dt);
            if (movedOnGround || dayNightRuns)
            {
                saveClock += dt;
                if (saveClock > (movedOnGround ? 4f : 20f)) { saveClock = 0; Save(); }
            }
        }
        void RefreshFieldFeedback()
        {
            int mark=Working?locked:hover;
            bool pouring=PouringCells!=0 && State.HasRowCan;
            if (Tool==GardenTool.Fish) mark=-1;
            World.Target(Placing || ChargingWater || pouring || pullCrop!=null ? -1 : mark,Reachable(mark));
            int hand=-1;
            string hint;
            if(ChargingWater)hint=WaterCharge01>=1f ? "松开浇灌" : "按住蓄水";
            else if(PlacingSprinkler)hint=SprinklerPlacementHint(hover);
            else if(PlacingGarden)hint=GardenPlacementHint();
            else if(Working || Hud.Panel!=ScreenPanel.None)hint=string.Empty;
            else if(InsideCottage)hint=CottageHint();
            else if(Tool==GardenTool.Fish && (fishing!=null || FishingCatalog.Current.Near(Player.position)!=null))
                hint=FishingHint();
            else if(World.Insects.Aim(State, Player.position, Player.forward)!=null)
                hint="F  扑网";
            else
            {
                var (place,tree,sprinkler,harvest,garden,find,resident)=FieldInteraction();
                if(harvest>=0)
                {
                    var plot=State.plots[harvest];
                    var crop=State.Definition(plot.crop);
                    hint=State.HarvestBlockReason(plot,crop);
                    if(hint==null)
                    {
                        hand=harvest;
                        if(handHintCrop!=crop)
                        {
                            handHintCrop=crop;
                            handHarvestHint=crop.rootGripHeight>0 ? $"E  拔{crop.name}" : $"E  采{crop.name}";
                        }
                        hint=handHarvestHint;
                    }
                }
                else hint=place switch
                {
                    ScreenPanel.Shipping => "E  打开出货箱",
                    ScreenPanel.Home => "E  回小屋",
                    ScreenPanel.Ranch => State.NestEggs > 0 ? "E  鸡舍 · 巢里有蛋" : "E  看小麦的鸡舍",
                    ScreenPanel.FishAlbum => "E  河湾鱼册",
                    ScreenPanel.Pasture => "E  牧棚",
                    ScreenPanel.Market => "E  和阿芦聊聊",
                    ScreenPanel.Kitchen => "E  做菜",
                    ScreenPanel.Workshop => "E  木工台",
                    ScreenPanel.Orders => "E  查看早市订单",
                    _ when sprinkler>=0 => "E  收回小喷灌器",
                    _ when garden!=null => "E  收回" + garden.Definition.label,
                    _ when find!=null => find.Hint,
                    _ when resident!=null => resident.Profile.Hint,
                    _ when tree!=null => FruitHint(tree),
                    _ => Reachable(mark) ? Describe(mark) : string.Empty
                };
            }
            World.SetHandHarvestTarget(hand);
            Hud.Tick(hint);
        }

        bool HitsUI(EventSystem events,Vector2 screen)
        {
            uiPointer??=new PointerEventData(events);
            uiPointer.Reset();
            uiPointer.position=screen;
            uiHits.Clear();
            events.RaycastAll(uiPointer,uiHits);
            return uiHits.Exists(hit=>hit.module is UnityEngine.UI.GraphicRaycaster);
        }
        int InteractionCell()=>hover>=0?hover:World.GridAt(Player.position+Player.forward*.8f);
        bool CanReachSprinkler(int cell)=>State.HasSprinkler(cell) && Reachable(cell);

        void LateUpdate()
        {
            if(World==null||!Player)return;
            var talking = Hud.Panel == ScreenPanel.Resident ? Talker : null;
            World.TickResidents(State, Player.position, talking, Time.deltaTime);
            World.TickPastures(State, Player.position, Time.deltaTime);
            Vector3? sideSubject = Hud.Panel switch
            {
                ScreenPanel.Ranch => World.ChickenYard.ViewCenter,
                ScreenPanel.Pasture => ActivePasture?.ViewCenter,
                ScreenPanel.FishAlbum => World.Aquarium.ViewCenter,
                ScreenPanel.Wardrobe => WardrobeCenter,
                ScreenPanel.Resident => talking?.ViewCenter,
                _ => null
            };
            World.Frame(Player.position, sideSubject: sideSubject, fishingTarget: FishingCameraTarget,
                sideZoom: Hud.Panel == ScreenPanel.Wardrobe ? WardrobeZoom : 3.8f);
            World.Sound.UpdateAmbience(World, State, Player.position, Time.unscaledDeltaTime);
            TickCookingView();
            World.FaceKitchenSteam();
            World.ChickenYard.Tick(Time.deltaTime, State.HenShouldRoost, Player.position);
            World.Aquarium.Tick(Time.time);
        }
        bool Near(Vector3 p,float d)=>Vector3.Distance(Flat(Player.position),p)<d;
        ScreenPanel Nearby()
        {
            var p=Flat(Player.position);
            float box=Vector3.Distance(p,World.Shipping), home=Vector3.Distance(p,World.Door);
            if(box<1.52f && box<home)return ScreenPanel.Shipping;
            if(home<1.7f)return ScreenPanel.Home;
            if(World.ChickenYard.CanReach(p))return ScreenPanel.Ranch;
            if(World.Aquarium.CanReach(p))return ScreenPanel.FishAlbum;
            if(Near(World.Kitchen,1.53f))return ScreenPanel.Kitchen;
            if(Near(World.Workbench.position,1.24f))return ScreenPanel.Workshop;
            if(State.Open && Near(World.OrderBoardPosition,1.18f) && (p-World.OrderBoardPosition).sqrMagnitude<(p-World.Shop).sqrMagnitude)return ScreenPanel.Orders;
            return Near(World.Shop,1.9f)?ScreenPanel.Market:ScreenPanel.None;
        }
        string Describe(int i)
        {
            var plot=State.plots[i];
            if(!plot.tilled)return Tool==GardenTool.Hoe?"左键  翻土":"生土  ·  选锄头";
            var crop=State.Definition(plot.crop);
            if(crop==null)
            {
                if(Tool==GardenTool.Water)return plot.wet?"已浇水":"左键  浇水";
                if(Tool==GardenTool.Seed)return State.Item(Seed.id).seeds>0?"左键  播种":"种子用完了";
                return "可播种";
            }
            bool ripe = crop.IsRipe(plot);
            string stageLabel = ripe ? null : crop.StageFor(plot)?.label ?? "已播种";
            string status;
            if(crop.RepeatHarvest && Tool==GardenTool.Hoe)status="左键移除";
            else if(ripe)status=Tool==GardenTool.Pick?"左键收获":"已成熟";
            else if(plot.wet)status="已浇水";
            else status=Tool==GardenTool.Water?"左键浇水":"缺水";
            if(crop!=inspectedCrop || status!=cropStatus || stageLabel!=cropStageLabel)
            {
                inspectedCrop=crop;
                cropStatus=status;
                cropStageLabel=stageLabel;
                cropHint=stageLabel==null ? crop.name+"  ·  "+status : crop.name+"  ·  "+stageLabel+"  ·  "+status;
            }
            return cropHint;
        }
        public bool SelectSceneLook(string id,bool remember=true)
        {
            if(!HarborSceneLooks.Apply(id))return false;
            HarborLighting.Apply(true);
            if(remember && lookPreferenceKey!=null)
            {
                PlayerPrefs.SetString(lookPreferenceKey,id);
                if(!isolatedRun)PlayerPrefs.SetInt(StylizedPreference,1);
                PlayerPrefs.Save();
            }
            if(Hud!=null && Hud.Panel==ScreenPanel.SceneLooks)Hud.Open(ScreenPanel.SceneLooks);
            return true;
        }
        internal void CycleSceneLook()
        {
            var looks=HarborSceneLooks.All;
            int index=0;
            while(index<looks.Count && looks[index].id!=HarborSceneLooks.Current.id)index++;
            var next=looks[(index+1)%looks.Count];
            if(SelectSceneLook(next.id) && Hud.Panel!=ScreenPanel.SceneLooks)Hud.Toast(next.label);
        }
        internal void CycleLightTreatment()
        {
            var next=HarborSceneLooks.LightTreatment switch
            {
                HarborLightTreatment.Original => HarborLightTreatment.Vibe,
                HarborLightTreatment.Vibe => HarborLightTreatment.Spec,
                _ => HarborLightTreatment.Original
            };
            HarborSceneLooks.SetLightTreatment(next);
            if(!isolatedRun)
            {
                PlayerPrefs.SetInt(LightTreatmentPreference,(int)next);
                PlayerPrefs.Save();
            }
            Hud.Open(ScreenPanel.SceneLooks);
        }

        internal void ToggleForegroundFade()
        {
            bool active=!World.Foreground.Enabled;
            World.Foreground.Enabled=active;
            if(!isolatedRun)
            {
                PlayerPrefs.SetInt(ForegroundFadePreference,active?1:0);
                PlayerPrefs.Save();
            }
            Hud.Open(ScreenPanel.SceneLooks);
        }
        static readonly string[] RenderingPreferences =
        {
            StylizedPreference, ForegroundFadePreference, LightTreatmentPreference, HarborOrchard.ModePreference,
            AmbientOcclusionPreference, EdgePreference, CharacterLinePreference, CharacterFinishPreference,
            GroundContactPreference, NightLightsPreference, ShelterLightPreference, WorkshopMaterialPreference,
            RiverMistPreference, MeadowGrassPreference, ShoreReflectionPreference, NightGlowPreference, WinterSurfacePreference, WindowLightPreference
        };

        void ApplyRenderingFeatures(bool baseline)
        {
            ConfigureCharacterLines(baseline);
            ConfigureGroundContact(baseline);
            ConfigureAmbientOcclusion();
            ConfigureEdgeStability(baseline);
            ConfigureCharacterFinish(baseline);
            ConfigureShelterLight(baseline);
            ConfigureWorkshopMaterials(baseline);
            ConfigureRiverMist(baseline);
            ConfigureMeadowGrass(baseline);
            ConfigureShoreReflection(baseline);
            ConfigureNightGlow(baseline);
            ConfigureWinterSurface(baseline);
            ConfigureWindowLight(baseline);
        }

        internal void RestoreDetailedRendering()
        {
            if (!isolatedRun)
            {
                foreach (string key in RenderingPreferences) PlayerPrefs.DeleteKey(key);
                PlayerPrefs.Save();
            }

            HarborLighting.Apply(true);
            HarborSceneLooks.SetLightTreatment(DefaultLightTreatment);
            World.Foreground.Enabled = true;
            World.Orchard.SetMode(HarborOrchard.DefaultMode);
            ApplyRenderingFeatures(baseline: false);
            ConfigureDayNight(fixedLighting: !dayNightRuns);
            Hud.Open(ScreenPanel.SceneLooks);
        }

        public void OpenLookMenu()=>OpenFieldPanel(ScreenPanel.SceneLooks);
        internal void ToggleSoundEffects()
        {
            var sound = World.Sound;
            sound.SetEffects(!sound.EffectsEnabled, remember: !isolatedRun);
            Hud.Open(ScreenPanel.Controls);
        }
        internal void ToggleAmbience()
        {
            var sound = World.Sound;
            sound.SetAmbience(!sound.AmbienceEnabled, remember: !isolatedRun);
            Hud.Open(ScreenPanel.Controls);
        }
        internal bool TryOpenBagFromKey(bool pressed)
        {
            if(!pressed || ShowcaseOwnsInput || Working || Placing)return false;
            OpenFieldPanel(ScreenPanel.Bag);
            return true;
        }

        internal void OpenFieldPanel(ScreenPanel panel)
        {
            if(Resting || Working || Placing || Hud.Panel!=ScreenPanel.None)return;
            CancelWaterCharge();
            Hud.Open(panel);
        }
        public void SelectTool(GardenTool tool)
        {
            if(Working || Placing)return;
            if(tool!=Tool) { CancelFishing(); CancelWaterCharge(); }
            Tool=tool;Hud?.Refresh();
        }
        public void EquipSeed(Crop crop){if(InsideCottage || !HasSeed(crop))return;Seed=crop;SelectTool(GardenTool.Seed);Hud.Close();}
        void UseTool(int cell, bool fromMouse, bool releasedThisFrame)
        {
            if(Tool!=GardenTool.Water || !State.HasRowCan || releasedThisFrame)
            {
                BeginWork(cell);
                return;
            }
            if((uint)cell>=State.plots.Length)return;
            if(State.HasSprinkler(cell)){Hud.Toast(State.WateringBlockReason(State.plots[cell]));return;}
            if(!Reachable(cell)){Hud.Toast("再靠近一点菜田");return;}
            waterAnchor=cell;
            waterFromMouse=fromMouse;
            waterPressedAt=Time.unscaledTime;
            var aim=Flat(HarborWorld.Center(cell)-Player.position);
            if(World.GridAt(Player.position)==cell)aim=Player.forward;
            waterDirection=Mathf.Abs(aim.x)>Mathf.Abs(aim.z)
                ? new Vector2Int(aim.x>0?1:-1,0) : new Vector2Int(0,aim.z>0?1:-1);
            Player.rotation=Quaternion.LookRotation(new Vector3(waterDirection.x,0,waterDirection.y));
            UpdateWaterPreview();
        }

        void UpdateWaterPreview()
        {
            float charge=WaterCharge01;
            WaterPreviewMask=State.RowWateringMask(waterAnchor,waterDirection,charge>=1f);
            World.PreviewWatering(waterAnchor,WaterPreviewMask,charge);
        }

        void CancelWaterCharge()
        {
            if(!ChargingWater)return;
            waterAnchor=-1;
            WaterPreviewMask=0;
            World.PreviewWatering(-1,0,0f);
        }

        void ReleaseWaterCharge()
        {
            int anchor=waterAnchor, cells=WaterPreviewMask;
            bool full=WaterCharge01>=1f;
            CancelWaterCharge();
            if(cells==0)
            {
                Hud.Toast(State.WateringBlockReason(State.plots[anchor]));
                return;
            }
            if(!BeginWork(anchor,Tool,cells))return;
            if(full)Player.rotation=Quaternion.LookRotation(new Vector3(waterDirection.x,0,waterDirection.y));
        }

        internal bool BeginWork(int index) => BeginWork(index,Tool);

        bool BeginWork(int index,GardenTool tool,int waterCells=0)
        {
            if(tool==GardenTool.Fish||Working||Placing||ChargingWater||Hud.Panel!=ScreenPanel.None||index<0||index>=State.plots.Length||State.HasSprinkler(index))return false;
            if(!Reachable(index)){Hud.Toast("再靠近一点菜田");return false;}
            if(tool==GardenTool.Water && State.HasRowCan && waterCells==0)
            {
                string reason=State.WateringBlockReason(State.plots[index]);
                if(reason!=null){Hud.Toast(reason);return false;}
            }
            if(tool==GardenTool.Hoe)
            {
                var plant=State.plots[index];
                var crop=State.Definition(plant.crop);
                if(crop!=null && crop.RepeatHarvest)
                {
                    removal=(index,plant,crop);
                    Hud.Open(ScreenPanel.ClearCrop);
                    return true;
                }
            }
            locked=index;actionCells=waterCells!=0?waterCells:1<<index;actionTime=0;applied=false;actionTool=tool;actionSeed=Seed;
            var dir=Flat(HarborWorld.Center(index)-Player.position);
            if(dir.sqrMagnitude>.01f)Player.rotation=Quaternion.LookRotation(dir);
            if(tool==GardenTool.Pick)StartRootPull(index);
            return true;
        }
        void ApplyWork()
        {
            int changedCells=0, count=0;
            string feedback=null;
            var harvested=actionTool==GardenTool.Pick ? State.Definition(State.plots[locked].crop) : null;
            for(int cell=0;cell<State.plots.Length;cell++)
            {
                if((actionCells & (1<<cell))==0)continue;
                if(State.Tend(cell,actionTool,actionSeed,out var message))
                {
                    changedCells|=1<<cell;
                    count++;
                }
                feedback=message;
            }
            if(count>0)
            {
                if(actionTool==GardenTool.Seed)RecordSliceSowing(changedCells);
                if (actionTool == GardenTool.Pick) World.Sound.Play(HarborCue.Harvest);
                else if (actionTool == GardenTool.Water) World.Sound.Play(HarborCue.Water);
                else if (actionTool == GardenTool.Hoe) World.Sound.Play(HarborCue.Hoe);
                if(pullCrop!=null)
                {
                    World.ReleaseHarvestedPlant(locked);
                    rootTransferred=true;
                }
                World.Refresh(State);
                int drawn=0, group=0;
                for(int cell=0;cell<State.plots.Length;cell++)
                {
                    if((changedCells & (1<<cell))==0)continue;
                    int next=++group*puffs.Length/count;
                    if(pullCrop==null)Burst(cell,actionTool,drawn,next);
                    drawn=next;
                }
                Save();Hud.Refresh();
            }
            if(count==0)Hud.Toast(feedback);
            else if(harvested!=null)Hud.Harvested(harvested,count);
        }

        internal void CancelClearCrop()=>removal=default;
        internal void ConfirmClearCrop()
        {
            if(Hud.Panel!=ScreenPanel.ClearCrop)return;
            var target=removal;
            Hud.Close();
            if(target.crop==null || !Reachable(target.cell) || State.plots[target.cell]!=target.plant)return;
            if(!State.ClearPlant(target.cell,target.crop))return;
            World.Refresh(State);
            Burst(target.cell,GardenTool.Hoe);
            Save();
            Hud.Refresh();
        }
        (ScreenPanel place,OrchardTree tree,int sprinkler,int harvest,GardenItem garden,WorkshopSite find,ResidentActor resident) FieldInteraction()
        {
            int cell=InteractionCell();
            if(CanReachSprinkler(cell))return (ScreenPanel.None,null,cell,-1,null,null,null);
            var place=Nearby();
            if(place!=ScreenPanel.None)return (place,null,-1,-1,null,null,null);
            var garden=GardenInReach();
            if(garden!=null)return (ScreenPanel.None,null,-1,-1,garden,null,null);
            var find=World.WorkshopFindInReach(Player.position,Player.forward);
            if(find!=null)return (ScreenPanel.None,null,-1,-1,null,find,null);
            if(ReachPasture()!=null)return (ScreenPanel.Pasture,null,-1,-1,null,null,null);
            var resident=World.ResidentInReach(Player.position,Player.forward);
            if(resident!=null)return (ScreenPanel.None,null,-1,-1,null,null,resident);
            var tree=World.PickableTreeNear(Player.position);
            return (ScreenPanel.None,tree,-1,tree!=null ? -1 : FacingHarvestCell(),null,null,null);
        }

        internal bool Interact()
        {
            if(Resting||Working||Placing||ChargingWater||Hud.Panel!=ScreenPanel.None)return false;
            if(InsideCottage)return InteractCottage();
            if(Tool==GardenTool.Fish && TryFishing())return true;
            var (place,tree,sprinkler,harvest,garden,find,resident)=FieldInteraction();
            if(sprinkler>=0)return TakeSprinkler(sprinkler);
            if(place!=ScreenPanel.None)
            {
                if(place==ScreenPanel.Pasture)ActivePasture=ReachPasture();
                Hud.Open(place);
                return true;
            }
            if(garden!=null)return PackGarden(garden);
            if(find!=null)return CollectWorkshopFind(find);
            if(resident!=null){OpenResident(resident);return true;}
            if(tree!=null)return BeginGather(tree);
            if(harvest<0)return false;
            var plot=State.plots[harvest];
            return State.HarvestBlockReason(plot,State.Definition(plot.crop))==null && BeginWork(harvest,GardenTool.Pick);
        }

        // Use the strip in front of the farmer, independent of the mouse and equipped tool.
        // An occupied young bed in front of a ripe one blocks harvesting through it.
        internal int FacingHarvestCell()
        {
            Vector3 forward=Player.forward, right=Player.right;
            float nearest=float.PositiveInfinity;
            int cell=-1;
            for(int i=0;i<State.plots.Length;i++)
            {
                if(string.IsNullOrEmpty(State.plots[i].crop) || !Reachable(i))continue;
                Vector3 offset=Flat(HarborWorld.Center(i)-Player.position);
                float along=Vector3.Dot(offset,forward);
                if(along<.18f || Mathf.Abs(Vector3.Dot(offset,right))>HarborWorld.Spacing*.5f)continue;
                float distance=offset.sqrMagnitude;
                if(distance>=nearest)continue;
                nearest=distance;cell=i;
            }
            return cell>=0 && State.Ripe(State.plots[cell])?cell:-1;
        }

        string FruitHint(OrchardTree tree)
        {
            int count=State.Remaining(tree.id), nights=State.NightsUntilRipe(tree.id);
            int inBag=State.Item(tree.cropId).produce;
            if(tree==hintTree && count==hintCount && nights==hintNights && inBag==hintBag)return treeHint;
            hintTree=tree;hintCount=count;hintNights=nights;hintBag=inBag;
            string name=State.Definition(tree.cropId).name;
            treeHint=count==0?$"{name}树  ·  {nights} 夜后结果"
                :inBag>=FarmState.StackLimit?$"{name}已装满  ·  枝上还有 {count} 枚"
                :$"E  采{name}  ·  枝上 {count} 枚";
            return treeHint;
        }
        public void Rest()
        {
            if (Resting || Hud.Panel != ScreenPanel.Home || State.day == int.MaxValue) return;
            restTransition = StartCoroutine(RestOvernight());
        }

        IEnumerator RestOvernight()
        {
            Hud.BeginNight();
            yield return FadeNight(0f, 1f, .24f);
            yield return null;

            int previousSeason = FarmCalendar.On(State.day).Index;
            int previousEggs = State.NestEggs;
            int earned = State.Sleep();
            ClearPuffs();
            Hud.Close();
            Warp(InsideCottage ? World.Cottage.Bed : World.Door + Vector3.back * .6f);
            World.Refresh(State, beganNewDay: true);
            ApplyFarmTime();
            HideServing();
            Hud.Refresh();
            Save();

            var dawn = FarmCalendar.On(State.day);
            if (previousSeason != dawn.Index)
            {
                Hud.ShowSeasonAtDawn(dawn);
                yield return new WaitForSecondsRealtime(.72f);
            }
            yield return FadeNight(1f, 0f, .30f);
            Hud.EndNight();
            restTransition = null;
            World.ShowMorningIrrigation(State);

            if (earned > 0)
            {
                World.Sound.Play(HarborCue.Coins);
                Hud.Toast($"出货到账  +{earned} 枚");
            }
            else if (State.Open && State.day == State.deliveryDay + 1) Hud.Toast("河岸早市开张了");
            else if (State.NestEggs > previousEggs) Hud.Toast($"{RanchCatalog.Current.henName}下了一枚蛋");
        }

        IEnumerator FadeNight(float from, float to, float seconds)
        {
            for (float elapsed = 0f; elapsed < seconds; elapsed += Time.unscaledDeltaTime)
            {
                Hud.SetNightOpacity(Mathf.SmoothStep(from, to, elapsed / seconds));
                yield return null;
            }
            Hud.SetNightOpacity(to);
        }
        public void Ship(Crop crop) => Ship(crop?.id);
        public void Unship(Crop crop) => Unship(crop?.id);
        internal void Ship(string itemId) => TransferShipment(itemId,true);
        internal void Unship(string itemId) => TransferShipment(itemId,false);

        void TransferShipment(string itemId, bool deposit)
        {
            if (Hud.Panel != ScreenPanel.Shipping || string.IsNullOrEmpty(itemId)) return;
            if (!(deposit ? State.Ship(itemId) : State.Withdraw(itemId))) return;
            Save();
            ClearSpentServing();
            World.SyncShippingSignal(State);
            Hud.Open(ScreenPanel.Shipping);
        }

        public void Cook(Recipe recipe) => Cook(recipe, 1);

        public void Cook(Recipe recipe, int servings)
        {
            if (Hud.Panel != ScreenPanel.Kitchen) return;
            if (State.Cook(recipe, servings, out var message))
            {
                Save();
                HideServing();
                World.SelectServing(recipe);
                servingRecipeId=recipe.id;
                servingSince=Time.timeAsDouble;
                cookStand=Flat(Player.position);
                cookGesture=World.CookMotion.WithinReach(cookStand);
                World.ShowKitchenSteam(true);
            }
            Hud.Open(ScreenPanel.Kitchen);
            Hud.Toast(message);
        }
        internal float CookingSeconds => servingRecipeId==null ? -1f : (float)(Time.timeAsDouble-servingSince);
        internal Vector3 CookingHand => rig.CookingHand;

        void TickCookingView()
        {
            float elapsed=CookingSeconds;
            if(elapsed<0)return;
            if(elapsed>=HarborCookMotion.PlateAt+7f)
            {
                HideServing();
                return;
            }
            if(cookGesture)
            {
                bool left=(Flat(Player.position)-cookStand).sqrMagnitude>.10f*.10f;
                bool otherWork=Working||Placing||approachingRoot;
                bool otherPanel=Hud.Panel!=ScreenPanel.None && Hud.Panel!=ScreenPanel.Kitchen;
                if(elapsed>=HarborCookMotion.PlateAt || left || otherWork || otherPanel)
                    FinishCookGesture();
                else World.CookMotion.Tick(elapsed,Player,World.Serving,rig,Mathf.Min(Time.deltaTime,.06f));
            }
            if(elapsed>=HarborCookMotion.PlateAt && !World.Serving.gameObject.activeSelf)
                World.ShowCookedDish(true);
        }

        void FinishCookGesture()
        {
            if(!cookGesture)return;
            cookGesture=false;
            rig.EndCookPose();
            World.CookMotion.Park();
        }

        void HideServing()
        {
            if(servingRecipeId==null)return;
            FinishCookGesture();
            World.ShowCookedDish(false);
            servingRecipeId=null;
        }

        void ClearSpentServing()
        {
            if(servingRecipeId!=null && State.DishCount(servingRecipeId)==0)
                HideServing();
        }

        public void SellDish(Recipe recipe)
        {
            if(Hud.Panel!=ScreenPanel.Market)return;
            if(State.SellDish(recipe,out var message))
            {
                ChangedMarket();
                ClearSpentServing();
            }
            Hud.Toast(message);
        }
        internal void SetOrderTracked(int dueDay, string orderId, bool tracked)
        {
            var panel = Hud.Panel;
            if (panel != ScreenPanel.Orders && (panel != ScreenPanel.Bag || tracked)) return;
            if (!State.SetOrderTracked(dueDay,orderId,tracked)) return;
            Save();
            Hud.Open(panel);
        }

        public void DeliverOrder()
        {
            if(Hud.Panel!=ScreenPanel.Orders || !State.FillOrder())return;
            var receipt=State.DeliveredOrderToday;
            if(IsMarketSlice && State.day==sliceLayout.day && receipt.id==sliceLayout.order) SlicePaid=true;
            Save();
            ClearSpentServing();
            World.Receiving.Handoff(State,rig.HandoffPoint);
            World.Sound.Play(HarborCue.Coins);
            Hud.Refresh();Hud.Open(ScreenPanel.Orders);
            Hud.Toast($"已交付{receipt.title}，收入 {receipt.reward} 枚");
        }
        public void HandIn()
        {
            if (Hud.Panel != ScreenPanel.Market || !State.Deliver()) return;
            ChangedMarket();
            World.Sound.Play(HarborCue.Coins);
            Hud.Toast("收到 10 枚零钱和木花箱");
        }
        public void Buy(Crop c) => Buy(c,1);
        public bool Buy(Crop c,int count)
        {
            if(Hud.Panel!=ScreenPanel.Market || !State.Buy(c,count)) return false;
            ChangedMarket();
            Hud.Toast($"{c.name}种  +{count} 袋");
            return true;
        }
        public void Sell(FarmProduct c)
        {
            if (Hud.Panel != ScreenPanel.Market || State.Sell(c) <= 0) return;
            ChangedMarket();
            World.Sound.Play(HarborCue.Coins);
            Hud.Toast("卖出一个" + c.name);
        }
        public void Refill(){if(Hud.Panel==ScreenPanel.Market&&State.Supply()){ChangedMarket();Hud.Toast("收好阿芦的种子");}}
        void ChangedMarket(){World.Refresh(State);Hud.Refresh();Hud.Open(ScreenPanel.Market);Save();}
        internal void BuyRowCan()
        {
            if(Hud.Panel!=ScreenPanel.Market || !State.BuyRowCan())return;
            ChangedMarket();
            Hud.Toast("长嘴水壶装好了");
        }

        internal void BuySprinkler()
        {
            if(Hud.Panel!=ScreenPanel.Market || !State.BuySprinkler())return;
            ChangedMarket();
            Hud.Toast("小喷灌器已放入竹篮");
        }

        internal void StartSprinklerPlacement()
        {
            if(InsideCottage || Hud.Panel!=ScreenPanel.Bag || State.SprinklersInBag<=0 || Working || Placing)return;
            Hud.Close();
            PlacingSprinkler=true;
        }
        internal bool AimSprinkler(int cell)
        {
            if(!PlacingSprinkler)return false;
            bool valid=Reachable(cell) && State.CanInstallSprinkler(cell);
            World.PreviewSprinkler(cell,valid);
            return valid;
        }
        string SprinklerPlacementHint(int cell)
        {
            if(cell<0)return "指向菜田  ·  Esc 取消";
            if(!Reachable(cell))return "走近菜田  ·  Esc 取消";
            if(!State.CanInstallSprinkler(cell))return "请选择空地  ·  Esc 取消";
            return "左键 安装  ·  Esc 取消";
        }
        internal bool PlaceSprinkler(int cell)
        {
            if(!PlacingSprinkler || !Reachable(cell) || !State.InstallSprinkler(cell))return false;
            CancelPlace();
            World.Refresh(State);
            Hud.Refresh();
            Save();
            return true;
        }
        internal bool TakeSprinkler(int cell)
        {
            if(Working || Placing || Hud.Panel!=ScreenPanel.None || !Reachable(cell) || !State.TakeSprinkler(cell))return false;
            World.Refresh(State);
            Hud.Refresh();
            Save();
            Hud.Toast("小喷灌器已收回竹篮");
            return true;
        }

        internal void CancelPlace()
        {
            EndGardenPlacement();
            if(PlacingSprinkler){World.PreviewSprinkler(-1,false);PlacingSprinkler=false;}
        }
        internal void Reload()
        {
            if (Resting)
            {
                StopCoroutine(restTransition);
                restTransition = null;
                Hud.EndNight();
                Hud.Close();
            }
            if(Hud.Panel is ScreenPanel.ClearCrop or ScreenPanel.Ranch or ScreenPanel.Pasture or ScreenPanel.Wardrobe)Hud.Close();
            Hud.ClearHarvestReceipt();
            EndRootPull();
            EndGather();
            CancelWaterCharge();
            if(Working && (actionTool==GardenTool.Water || actionTool==GardenTool.Pick))
            {
                actionTime=-1;
                locked=-1;
            }
            CancelPlace();
            World.StopMorningIrrigation();
            World.Sprouts.Clear();
            ClearPuffs();
            if(Hud.Panel==ScreenPanel.Resident)Hud.Close();
            Talker=null;
            ActivePasture=null;
            State=save.Read(State.crops);World.Insects.Reset();World.Refresh(State);World.RefreshResidents(State, true);
            rig.RefreshAttire();ApplyFarmTime();RestoreHomePosition();Hud.Refresh();
            ClearSpentServing();
            if(Hud.Panel is ScreenPanel.Market or ScreenPanel.FishAlbum)Hud.Open(Hud.Panel);
        }
        internal void Save()
        {
            if (InsideCottage) State.cottagePosition = Flat(World.Cottage.ToLocal(Player.position));
            else State.playerPosition = Flat(Player.position);
            save.Write(State);
        }
        void OnApplicationQuit(){if(Player&&State!=null)Save();}
        void OnApplicationFocus(bool focused){if(!focused){CancelInsectNet();CancelFishing();CancelWaterCharge();EndRootPull();EndGather();}}
        void OnApplicationPause(bool pause){if(pause && Player && State!=null){CancelInsectNet();CancelFishing();CancelWaterCharge();EndRootPull();EndGather();Save();}}
        static Mesh MakeWaterDrop()
        {
            // The rounded head leads the splash. Its tapered tail trails the velocity.
            const int sides=8;
            float[] heights={-.39f,-.18f,.10f,.36f};
            float[] radii={.30f,.48f,.35f,.15f};
            Color32[] washes={new(182,223,227,255),new(145,205,221,255),new(161,217,232,255),new(195,232,240,255)};
            int tip=1+heights.Length*sides;
            var vertices=new Vector3[tip+1];
            var pigment=new Color32[vertices.Length];
            var triangles=new List<int>(heights.Length*sides*6);
            vertices[0]=Vector3.down*.50f;
            pigment[0]=washes[0];
            vertices[tip]=Vector3.up*.62f;
            pigment[tip]=new Color32(209,236,244,255);
            for (int ring=0;ring<heights.Length;ring++)
            {
                for (int i=0;i<sides;i++)
                {
                    float a=i*2*Mathf.PI/sides;
                    int here=1+ring*sides+i, next=1+ring*sides+(i+1)%sides;
                    vertices[here]=new Vector3(Mathf.Cos(a)*radii[ring],heights[ring],Mathf.Sin(a)*radii[ring]);
                    pigment[here]=(ring==1 || ring==2) && i==1 ? new Color32(227,247,250,255) : washes[ring];
                    if (ring==0) { triangles.Add(0); triangles.Add(here); triangles.Add(next); }
                    if (ring==heights.Length-1)
                    {
                        triangles.Add(here); triangles.Add(tip); triangles.Add(next);
                    }
                    else
                    {
                        triangles.Add(here); triangles.Add(here+sides); triangles.Add(next);
                        triangles.Add(next); triangles.Add(here+sides); triangles.Add(next+sides);
                    }
                }
            }
            var mesh=new Mesh { name="Water splash drop", vertices=vertices, colors32=pigment };
            mesh.SetTriangles(triangles,0);
            mesh.RecalculateNormals();
            mesh.RecalculateBounds();
            return mesh;
        }

        static Mesh MakeSoilClod()
        {
            var rim=new Vector3[]{new(.46f,.04f,.07f),new(.12f,-.02f,.39f),new(-.51f,.03f,.02f),new(-.09f,-.10f,-.42f)};
            var crown=new Vector3(-.09f,.42f,.04f);
            var basePoint=new Vector3(.11f,-.32f,-.07f);
            var corners=new Vector3[24];
            var triangles=new int[corners.Length];
            for(int i=0;i<rim.Length;i++)
            {
                int v=i*6,next=(i+1)%rim.Length;
                corners[v]=crown; corners[v+1]=rim[next]; corners[v+2]=rim[i];
                corners[v+3]=basePoint; corners[v+4]=rim[i]; corners[v+5]=rim[next];
            }
            for(int i=0;i<triangles.Length;i++)triangles[i]=i;
            var mesh=new Mesh {name="Root soil clod",vertices=corners,triangles=triangles};
            mesh.RecalculateNormals();
            return mesh;
        }

        void Burst(int index,GardenTool tool,int first=0,int end=-1,bool rootSoil=false)
        {
            bool water=tool==GardenTool.Water;
            wateringSplash=water;
            string color=water?"ffffff":tool==GardenTool.Pick?"e7b779":tool==GardenTool.Seed?"d6ae72":"c79f75";
            if(rootSoil)
            {
                color=State.plots[index].wet?"986d57":"b88962";
                if(!soilClod)soilClod=MakeSoilClod();
            }
            var material=World.Tint(color);
            var centre=HarborWorld.Center(index);
            var flow=water?Flat(centre-Player.position).normalized:Vector3.zero;
            if(end<0)end=puffs.Length;
            for(int i=first;i<end;i++)
            {
                ref var puff=ref puffs[i];
                float a=i*2.4f;
                var radial=new Vector3(Mathf.Cos(a),0,Mathf.Sin(a));
                puff.filter.sharedMesh=water?waterDrop:rootSoil?soilClod:cubePuff;
                puff.renderer.sharedMaterial=material;
                puff.renderer.shadowCastingMode=water?UnityEngine.Rendering.ShadowCastingMode.Off:UnityEngine.Rendering.ShadowCastingMode.On;
                if (water)
                {
                    float spread=Mathf.Repeat(.42f+i*.618034f+index*.07f,1);
                    float lift=Mathf.Repeat(.27f+i*.41421f,1);
                    float width=Mathf.Lerp(.044f,.067f,lift);
                    puff.size=new Vector3(width,width*Mathf.Lerp(1.55f,2.15f,spread),width);
                    puff.transform.position=centre+radial*(.055f+.12f*spread)+Vector3.up*(.14f+.025f*lift);
                    puff.velocity=radial*(.24f+.61f*spread)+flow*.18f+Vector3.up*(.67f+.53f*lift);
                    puff.life=.33f+.17f*lift;
                    puff.transform.rotation=Quaternion.FromToRotation(Vector3.up,-puff.velocity.normalized);
                }
                else if(rootSoil)
                {
                    float grain=Mathf.Repeat(i*.618f+index*.17f,1);
                    float width=Mathf.Lerp(.049f,.094f,grain);
                    puff.size=new Vector3(width,width*(1.04f-.38f*grain),width*(.58f+.36f*grain));
                    puff.transform.position=centre+radial*(.055f+.08f*grain)+Vector3.up*.14f;
                    puff.transform.rotation=Quaternion.Euler(i*31f,index*19f+i*62f,i*28f);
                    puff.velocity=radial*(.23f+.43f*grain)+Vector3.up*(.62f+.48f*grain);
                    puff.life=.23f+.15f*grain;
                }
                else
                {
                    puff.size=Vector3.one*.09f;
                    puff.transform.position=centre+radial*.15f+Vector3.up*.16f;
                    puff.velocity=radial*.7f+Vector3.up*(.82f+.12f*(i%4));
                    puff.life=.39f;
                    puff.transform.rotation=Quaternion.identity;
                }
                puff.transform.localScale=puff.size;
                puff.transform.gameObject.SetActive(true);
            }
        }

        void TickPuffs(float dt)
        {
            for(int i=0;i<puffs.Length;i++)
            {
                ref var puff=ref puffs[i];
                if(puff.life<=0)continue;
                puff.life-=dt;
                puff.velocity.y-=(wateringSplash ? 4.2f : 3.5f)*dt;
                puff.transform.position+=puff.velocity*dt;
                if(puff.life<=0 || (wateringSplash && puff.transform.position.y<.10f))
                {
                    puff.life=0;
                    puff.transform.gameObject.SetActive(false);
                    continue;
                }
                if(wateringSplash) puff.transform.rotation=Quaternion.FromToRotation(Vector3.up,-puff.velocity.normalized);
                puff.transform.localScale=puff.size*Mathf.Clamp01(puff.life/(wateringSplash ? .11f : .18f));
            }
        }

        void ClearPuffs()
        {
            for (int i=0;i<puffs.Length;i++)
            {
                if (puffs[i].life<=0) continue;
                puffs[i].life=0;
                puffs[i].transform.gameObject.SetActive(false);
            }
        }

        void OnDestroy()
        {
            fishingView?.Dispose();
            rig?.Dispose();
            World?.CharacterLines.Release();
            World?.RiverMist.Dispose();
            World?.MeadowGrass.Dispose();
            World?.GroundContact.Dispose();
            World?.WinterSurface.Dispose();
            SetAmbientOcclusion(ambientOcclusionWasActive);
            World?.ShelterLight.Dispose();
            if (waterDrop) Destroy(waterDrop);
            if (soilClod) Destroy(soilClod);
        }
    }
}
