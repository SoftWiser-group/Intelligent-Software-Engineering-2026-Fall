using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    public sealed partial class HarborWorld
    {
        public const float Spacing=1.12f;
        public readonly Vector3 Door=new(-5.15f,0,1.32f), Shop=new(4.55f,0,1.40f), Shipping=new(-3.05f,0,.95f);
        public readonly Vector3 OrderBoardPosition=new(2.43f,0,2.39f);
        public readonly Transform OrderBoard;
        public readonly Vector3 Kitchen = new(-1.32f, 0, 3.64f);
        public Transform Serving {get;private set;}
        internal HarborCookMotion CookMotion {get;}
        readonly Transform shippingSignal;
        readonly Quaternion raisedSignalRotation, loweredSignalRotation;
        internal bool ShippingSignalRaised => Quaternion.Angle(shippingSignal.localRotation,raisedSignalRotation)<1f;
        readonly Transform stove;
        readonly Dictionary<string,Transform> platedDishes = new();
        readonly GameObject cookingSteam;
        readonly HarborWeatherVisuals weather;
        internal readonly HarborTrailWater TrailWater=new();
        internal readonly HarborWinterSurface WinterSurface=new();
        internal HarborAudio Sound { get; }
        readonly FieldSprinklerView irrigation;
        internal readonly HarborSproutReveal Sprouts = new();
        internal int SprinklerPreviewMask => irrigation.PreviewMask;
        internal int WateringPreviewMask => irrigation.WateringPreviewMask;
        internal void PreviewWatering(int anchor,int mask,float charge01) => irrigation.PreviewWatering(anchor,mask,charge01);
        internal bool MorningSprayVisible => irrigation.Spraying;
        internal bool InstalledSprinklerVisible(int cell) => irrigation.InstalledVisible(cell);
        internal void PreviewSprinkler(int cell,bool valid) => irrigation.Preview(cell,valid);
        internal void ShowMorningIrrigation(FarmState state) => irrigation.PlayAtDawn(state);
        internal void StopMorningIrrigation() => irrigation.StopSpray();
        public bool RainVisible => weather.Visible;
        internal event Action<bool> RainChanged;
        public int RainStreakCount => weather.StreakCount;
        public readonly Camera View;
        internal HarborCharacterLines CharacterLines { get; }
        internal HarborRiverMist RiverMist { get; }
        internal HarborMeadowGrass MeadowGrass { get; }
        internal HarborShoreReflection ShoreReflection { get; }
        internal HarborBank Bank { get; }
        internal Transform RiverLanding { get; }
        internal HarborGroundContact GroundContact { get; }
        internal HarborPracticalLighting PracticalLights { get; }
        internal HarborCottage Cottage { get; }
        internal HarborInsects Insects { get; }
        internal HarborNightGlow NightGlow { get; }
        internal HarborShelterLight ShelterLight { get; }
        internal HarborChickenYard ChickenYard { get; }
        internal HarborAquarium Aquarium { get; }
        internal readonly HarborForegroundCutaway Foreground;
        public readonly HarborOrchard Orchard;
        public readonly Transform Aru, Awning, SeedDisplay;
        internal readonly Transform AruDryCap, AruRainHat;
        internal readonly HarborMarketReceiving Receiving;
        readonly Transform root;
        readonly Dictionary<string,Transform> bearingTrees = new();
        readonly OrchardTree[] orchardPlots;
        readonly Material paint, soilPaint, wetSoilPaint, sodPaint;
        readonly Dictionary<string,GameObject> prefabs=new();
        readonly Dictionary<string,Material> colors=new();
        readonly Dictionary<string,Material> cropPaints=new();
        readonly Mesh[] soilMeshes=new Mesh[3];
        readonly MeshFilter[] beds=new MeshFilter[16];
        readonly Transform[] plants=new Transform[16], seedMarkers=new Transform[16];
        readonly (string model,string material)[] stages=new (string,string)[16];
        readonly GameObject[] seeds=new GameObject[16];
        readonly Transform cursor;
        readonly MeshRenderer handHarvestMarker;
        static Mesh handHarvestMesh;
        internal int HandHarvestTarget { get; private set; } = -1;
        internal int ToolTarget => lastTarget;
        readonly Transform[] corners=new Transform[8];
        Transform farmerContact;
        internal IReadOnlyList<HarborSeasonalPlant> SeasonalBeds { get; }
        int lastTarget=-2;bool lastReach;
        Vector3 focus;
        (Vector3 position,Quaternion rotation,float size,double started)? cameraReturn;
        internal const float ShowcaseBlendSeconds=.40f;
        public const float DefaultZoom=6.05f;
        float zoom=DefaultZoom;
        static readonly Vector3 CameraOffset = new(6.4f,12.5f,-15f);
        static readonly Quaternion GardenRotation = Quaternion.LookRotation(-CameraOffset);
        static readonly Vector3 ScreenRight = GardenRotation*Vector3.right;
        static readonly Vector3 ScreenUp = GardenRotation*Vector3.up;
        static readonly Vector3 FloorForward = Vector3.ProjectOnPlane(-CameraOffset,Vector3.up).normalized;
        public void Zoom(float delta)
        {
            if (Cottage.Active) Cottage.Zoom(delta);
            else SetZoom(zoom - delta * .67f);
        }
        public void SetZoom(float metres)=>zoom=Mathf.Clamp(metres,3.4f,7.3f);
        public HarborWorld(Transform root, OrchardTree[] orchardPlots, int? orchardMode=null)
        {
            this.orchardPlots=orchardPlots;
            this.root=root;paint=Resources.Load<Material>("HarborArt/Painted");
            if (!paint) throw new InvalidOperationException("Missing HarborArt/Painted");
            Sound = new HarborAudio(root);
            soilPaint=Resources.Load<Material>("HarborArt/GroundPaint");
            if (!soilPaint) throw new InvalidOperationException("Missing HarborArt/GroundPaint");
            wetSoilPaint=new Material(soilPaint){name="Watered furrows"};
            sodPaint=HarborSceneLooks.MaterialFor("UnworkedField","",0,soilPaint);
            wetSoilPaint.SetFloat("_HarborWetFurrows",1);
            RenderSettings.ambientMode=AmbientMode.Flat;
            RenderSettings.ambientLight=new Color(.77f,.79f,.70f);
            var light=new GameObject("Morning sun").AddComponent<Light>();
            light.type=LightType.Directional;light.shadows=LightShadows.Soft;light.shadowStrength=.63f;
            light.intensity=1.08f;light.color=new Color(1f,.947f,.84f);light.transform.rotation=Quaternion.Euler(47,-41,0);
            RenderSettings.sun=light; QualitySettings.shadowDistance=45;
            View=new GameObject("Garden Camera",typeof(Camera),typeof(AudioListener)).GetComponent<Camera>();
            CharacterLines=new HarborCharacterLines(View);
            NightGlow=View.gameObject.AddComponent<HarborNightGlow>();
            RiverMist=new HarborRiverMist(View);
            ShoreReflection=root.gameObject.AddComponent<HarborShoreReflection>();
            Bank = new HarborBank();
            ShoreReflection.Initialize(View, Bank.WaterHeight);
            Foreground=root.gameObject.AddComponent<HarborForegroundCutaway>();
            View.tag="MainCamera";View.orthographic=true;View.orthographicSize=6.05f;
            View.allowHDR = true;
            View.nearClipPlane=.1f;View.farClipPlane=90;View.backgroundColor=new Color(.63f,.80f,.81f);View.clearFlags=CameraClearFlags.SolidColor;
            GroundContact = new HarborGroundContact(root);
            ShelterLight = new HarborShelterLight();
            var landscape = Model("Meadow", Vector3.zero);
            MeadowGrass=new HarborMeadowGrass(root, paint);
            var water=GameObject.CreatePrimitive(PrimitiveType.Plane);water.name="River";water.transform.SetParent(root);
            water.transform.localScale = new Vector3(12, 1, 12);
            water.transform.position = new Vector3(0, Bank.WaterHeight, 0);
            UnityEngine.Object.Destroy(water.GetComponent<Collider>());
            var riverRenderer = water.GetComponent<Renderer>();
            riverRenderer.sharedMaterial = Resources.Load<Material>("HarborArt/Water");
            var meadow = Bank.Bind(landscape, riverRenderer);
            RiverLanding = Model("RiverLanding", Vector3.zero);
            var cottage=Model("Cottage",new Vector3(-5.0f,0,3.22f),1f);
            NightGlow.Register(cottage);
            WinterSurface.BindRoof(Model("CottageSnow", Vector3.zero, parent: cottage).gameObject);
            var chest = Model("ShippingChest",Shipping,1.08f,5);
            shippingSignal = Array.Find(chest.GetComponentsInChildren<Transform>(true), child => child.name=="PickupFlag");
            if (!shippingSignal) throw new InvalidOperationException("Shipping chest has no pickup flag");
            raisedSignalRotation = shippingSignal.localRotation;
            // FBX parents may include axis conversion. Swing around the box front in world space.
            loweredSignalRotation = Quaternion.Inverse(shippingSignal.parent.rotation)
                * Quaternion.AngleAxis(-82f,chest.forward) * shippingSignal.rotation;
            BoxCollider("Shipping box",Shipping+Vector3.up*.37f,new(1.13f,.74f,.72f));
            stove=Model("OutdoorKitchen",Kitchen);
            CookMotion=new HarborCookMotion(this,stove);
            BoxCollider("Kitchen counter",Kitchen+Vector3.up*.47f,new Vector3(1.83f,.94f,.85f));
            SelectServing(null);
            cookingSteam=GameObject.CreatePrimitive(PrimitiveType.Quad);
            cookingSteam.name="Steam above the pot";
            cookingSteam.transform.SetParent(stove,false);
            cookingSteam.transform.localPosition=new Vector3(.44f,1.335f,.01f);
            cookingSteam.transform.localScale=new Vector3(.49f,.66f,1);
            UnityEngine.Object.Destroy(cookingSteam.GetComponent<Collider>());
            var steamRenderer=cookingSteam.GetComponent<MeshRenderer>();
            steamRenderer.sharedMaterial=Resources.Load<Material>("HarborArt/KitchenSteam");
            steamRenderer.shadowCastingMode=ShadowCastingMode.Off;
            steamRenderer.receiveShadows=false;
            cookingSteam.SetActive(false);
            Model("Stall",new Vector3(5.24f,0,3.1f),1f);
            Awning=Model("Awning",new Vector3(5.24f,0,3.1f));
            PracticalLights = new HarborPracticalLighting(position =>
            {
                var lantern = Model("HarborLantern", position);
                NightGlow.Register(lantern);
                return lantern;
            });
            Cottage = new HarborCottage(this, root);
            SeedDisplay=Model("SeedPacketTray",new Vector3(.24f,1.12f,-.595f),parent:Awning);
            weather=HarborWeatherVisuals.Create(root,cottage.GetComponentInChildren<MeshRenderer>(),Awning.GetComponentInChildren<MeshRenderer>());
            OrderBoard=Model("MarketOrderSign",OrderBoardPosition,1,8);
            var boardCollider=OrderBoard.gameObject.AddComponent<BoxCollider>();
            boardCollider.center=new Vector3(0,.64f,0);boardCollider.size=new Vector3(.78f,1.26f,.24f);
            Aru=Model("Aru",new Vector3(4.18f,0,2.03f),1.13f,183);
            AruDryCap=Array.Find(Aru.GetComponentsInChildren<Transform>(true),part=>part.name=="OtterDryCap");
            if(!AruDryCap)throw new InvalidOperationException("Aru has no separate dry cap");
            AruRainHat=Model("AruRainHat",Vector3.zero,parent:Aru);
            CharacterLines.Register(Aru);
            Receiving=new HarborMarketReceiving(this);
            BuildWorkshop();
            BuildResidents();
            BoxCollider("Grass collision",new(0,-.12f,0),new(33,.23f,24));
            BoxCollider("Cottage walls",new(-5,1.05f,3.22f),new(3.58f,2.1f,2.64f));BoxCollider("Stall counter",new(5.24f,.56f,3.1f),new(2.45f,1.12f,1.31f));
            BoxCollider("Aru collision",Aru.position+Vector3.up*.43f,new(.52f,.86f,.48f));
            ChickenYard = new HarborChickenYard(this, root);
            BuildPastures();
            Insects = new HarborInsects(this);
            Aquarium = new HarborAquarium(this, root);
            var grove = HarborGrove.Shared;
            Orchard=new HarborOrchard(HarborSceneLooks.MaterialFor("Tree","",0,paint),orchardMode);
            var grounded=new HarborContacts();
            foreach(var spec in orchardPlots)
            {
                var tree=PlantTree(spec.x,spec.z,spec.size,0,spec.id,grounded);
                bearingTrees.Add(spec.id,tree);
            }
            foreach (var planting in grove.Trees)
                PlantTree(planting.x, planting.z, planting.size, planting.yaw, null, grounded,
                    grove.Crowns(planting.species));
            grounded.Add(new(-5,.047f,3.22f),2.58f,1.83f);
            grounded.Add(new(5.24f,.047f,3.1f),1.74f,1.07f);
            grounded.Add(Kitchen+Vector3.up*.05f,1.06f,.62f);
            grounded.Add(Aru.position+Vector3.up*.05f,.46f,.33f);
            grounded.Add(Shipping+Vector3.up*.05f,.77f,.53f);
            grounded.Add(Aquarium.Position + Vector3.up * .032f, Aquarium.HalfWidth + .22f, .55f);
            GroundContact.SetReceiver(meadow, grounded.Build(root));
            var feet=new HarborContacts();feet.Add(Vector3.zero,.38f,.28f);farmerContact=feet.Build(root);
            Model("Fence",new(-.60f,0,5.35f));
            for(int i=0;i<19;i++)
            {
                bool flowers=i%3==0;
                float x=-8+i*.82f;
                // Deeper shrub crowns need room to move behind the rails.
                float z=(flowers ? 5.92f : 6.28f)+.10f*Mathf.Sin(i*2.2f);
                Model(flowers ? "Flowers" : "Shrub",new(x,0,z),.65f+.12f*(i%4),i*47);
            }
            foreach(var p in new[]{new Vector3(-6.8f,0,1.42f),new(-3.55f,0,2.09f),new(6.75f,0,2.15f),new(6.4f,0,-1.5f),new(6.9f,0,-2.2f),new(-4.2f,0,-3.8f),new(-5.1f,0,-4.01f),new(2.9f,0,-3.9f)}) Model("Flowers",p,.86f,p.x*39);
            SeasonalBeds = new[]
            {
                new HarborSeasonalPlant(Model("SeasonalHydrangea",new(-6.23f,0,1.28f),.97f,17f)),
                new HarborSeasonalPlant(Model("SeasonalHydrangea",new(6.49f,0,1.61f),.91f,113f))
            };
            soilMeshes[0]=MakePlotSurface(false,0xb9bd87,0x9ca56e,0xc1c38e);
            soilMeshes[1]=MakePlotSurface(true,0xb78361,0x8c5b48,0xc6936c);
            soilMeshes[2]=MakePlotSurface(true,0x654940,0x493837,0x805949);
            for(int i=0;i<beds.Length;i++){
                var node=new GameObject($"Plot {i/4+1}-{i%4+1}",typeof(MeshFilter),typeof(MeshRenderer));
                node.transform.SetParent(root);node.transform.position=Center(i);
                beds[i]=node.GetComponent<MeshFilter>();beds[i].sharedMesh=soilMeshes[0];
                node.GetComponent<Renderer>().sharedMaterial=sodPaint;
                seeds[i]=Block("Seed mound",Center(i)+Vector3.up*.086f,new(.20f,.058f,.14f),"aa8056");
            }
            irrigation=FieldSprinklerView.Create(this,root);
            CursorFrame(out cursor);
            handHarvestMarker=CreateHandHarvestMarker();
            Frame(new(-1,0,-3),true);
        }
        Transform PlantTree(float x, float z, float size, float yaw, string id, HarborContacts contacts,
            Mesh[] groveCrowns = null)
        {
            var tree=Model("Tree",new Vector3(x,0,z),size,yaw);
            Orchard.Add(tree, id, groveCrowns);
            BoxCollider("Tree trunk",new Vector3(x,.68f,z),new Vector3(.40f,1.36f,.40f));
            contacts.Add(new Vector3(x-.14f,.045f,z+.12f),1.14f*size,.86f*size);
            return tree;
        }
        public Transform FruitTreeTransform(string id)=>bearingTrees[id];
        public OrchardTree PickableTreeNear(Vector3 position)
        {
            float best=1.52f*1.52f;
            OrchardTree nearest=null;
            foreach(var tree in orchardPlots)
            {
                float dx=position.x-tree.x, dz=position.z-tree.z;
                float distance=dx*dx+dz*dz;
                if(distance>=best)continue;
                best=distance;
                nearest=tree;
            }
            return nearest;
        }
        public void SelectServing(Recipe recipe)
        {
            string key=recipe?.PlatedModel ?? Recipe.DefaultServingModel;
            if(Serving)Serving.gameObject.SetActive(false);
            if(!platedDishes.TryGetValue(key,out var dish))
            {
                dish=Model(key,new Vector3(-.34f,.95f,-.29f),1,0,stove);
                dish.gameObject.SetActive(false);
                platedDishes.Add(key,dish);
            }
            Serving=dish;
        }
        public void ShowCookedDish(bool visible)
        {
            Serving.gameObject.SetActive(visible);
            ShowKitchenSteam(visible);
        }

        internal void ShowKitchenSteam(bool visible)
        {
            if(visible)cookingSteam.transform.rotation=View.transform.rotation;
            cookingSteam.SetActive(visible);
        }

        internal void FaceKitchenSteam()
        {
            if(cookingSteam.activeSelf)cookingSteam.transform.rotation=View.transform.rotation;
        }
        void BoxCollider(string name,Vector3 p,Vector3 size){var go=new GameObject(name);go.transform.SetParent(root);go.transform.position=p;go.AddComponent<BoxCollider>().size=size;}
        Material PlantPaint(string name)
        {
            if (string.IsNullOrEmpty(name)) return paint;
            if (!cropPaints.TryGetValue(name,out var material))
            {
                material = Resources.Load<Material>("HarborArt/"+name);
                if (!material) throw new InvalidOperationException("Missing crop material "+name);
                cropPaints.Add(name,material);
            }
            return material;
        }

        public Transform Model(string key,Vector3 at,float size=1,float yaw=0,Transform parent=null,Material basePaint=null)
        {
            if(!prefabs.TryGetValue(key,out var src)){src=Resources.Load<GameObject>("HarborArt/"+key);if(!src)throw new InvalidOperationException("Missing model "+key);prefabs[key]=src;}
            var node=new GameObject(key).transform;node.SetParent(parent?parent:root,false);node.localPosition=at;node.localRotation=Quaternion.Euler(0,yaw,0);node.localScale=Vector3.one*size;
            var instance=UnityEngine.Object.Instantiate(src,node,false);
            foreach(var mesh in instance.GetComponentsInChildren<MeshRenderer>(true))
            {
                HarborSceneLooks.BindSurface(key,mesh,basePaint ? basePaint : paint);
                Foreground.Register(mesh);
                if (HarborSceneLooks.ReflectsInShore(key,mesh.name)) ShoreReflection.Mark(mesh);
            }
            foreach(var skin in instance.GetComponentsInChildren<SkinnedMeshRenderer>(true))
                HarborSceneLooks.BindSurface(key,skin,basePaint ? basePaint : paint);
            GroundContact.Register(key, node);
            ShelterLight.Register(key, node);
            return node;
        }
        public Material Tint(string hex)
        {
            if(colors.TryGetValue(hex,out var m))return m;
            m=new Material(paint);ColorUtility.TryParseHtmlString("#"+hex,out var c);m.SetColor("_BaseColor",c);colors.Add(hex,m);return m;
        }
        public GameObject Block(string name,Vector3 position,Vector3 size,string hex,Transform parent=null)
        {
            var go=GameObject.CreatePrimitive(PrimitiveType.Cube);go.name=name;UnityEngine.Object.Destroy(go.GetComponent<Collider>());
            go.transform.SetParent(parent?parent:root,false);go.transform.localPosition=position;go.transform.localScale=size;
            go.GetComponent<Renderer>().sharedMaterial=Tint(hex);return go;
        }
        void CursorFrame(out Transform handle)
        {
            handle=new GameObject("Target plot").transform;handle.SetParent(root);
            for(int i=0;i<4;i++){int sx=(i%2)*2-1,sz=(i/2)*2-1;
                corners[i*2]=Block("Corner",new(sx*.43f,.018f,sz*.535f),new(.22f,.032f,.046f),"fff2ab",handle).transform;
                corners[i*2+1]=Block("Corner",new(sx*.535f,.018f,sz*.43f),new(.046f,.032f,.22f),"fff2ab",handle).transform;}
            handle.gameObject.SetActive(false);
        }
        MeshRenderer CreateHandHarvestMarker()
        {
            var node=new GameObject("Hand harvest target",typeof(MeshFilter),typeof(MeshRenderer));
            node.transform.SetParent(root,false);
            node.transform.rotation=Quaternion.LookRotation(FloorForward);
            if(!handHarvestMesh)handHarvestMesh=MakeHandHarvestMesh();
            node.GetComponent<MeshFilter>().sharedMesh=handHarvestMesh;
            var renderer=node.GetComponent<MeshRenderer>();
            renderer.sharedMaterial=paint;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            node.SetActive(false);
            return renderer;
        }

        static Mesh MakeHandHarvestMesh()
        {
            // Two small inward-facing folds leave the produce and the soil colour visible.
            var vertices=new List<Vector3>(18);
            var colors=new List<Color32>(18);
            var triangles=new List<int>(48);
            Color32 amber=new(251,194,93,255), light=new(255,222,139,255), clay=new(169,99,55,255);
            foreach(int side in new[]{-1,1})
            {
                int first=vertices.Count;
                void Fold(float x,float z)
                {
                    vertices.Add(new Vector3(side*(x-.031f),0,z));
                    vertices.Add(new Vector3(side*x,.014f,z));
                    vertices.Add(new Vector3(side*(x+.031f),0,z));
                    colors.Add(amber);colors.Add(light);colors.Add(clay);
                }
                Fold(.407f,-.327f);
                Fold(.282f,-.220f);
                Fold(.407f,-.113f);
                for(int row=0;row<2;row++)
                    for(int edge=0;edge<2;edge++)
                    {
                        int a=first+row*3+edge,b=a+1,c=a+3,d=c+1;
                        triangles.AddRange(side>0 ? new[]{a,c,b,b,c,d} : new[]{a,b,c,b,d,c});
                    }
            }
            var mesh=new Mesh{name="Harvest chevrons"};
            mesh.SetVertices(vertices);mesh.SetColors(colors);mesh.SetTriangles(triangles,0);
            mesh.RecalculateNormals();mesh.RecalculateBounds();
            return mesh;
        }

        internal void SetHandHarvestTarget(int cell)
        {
            if((uint)cell>=beds.Length)cell=-1;
            if(HandHarvestTarget==cell)return;
            HandHarvestTarget=cell;
            if(cell>=0)handHarvestMarker.transform.position=Center(cell)+Vector3.up*.122f;
            handHarvestMarker.gameObject.SetActive(cell>=0);
        }

        internal MeshFilter PlotSurface(int index)=>beds[index];

        // The soil study retains the old flat white meshes for its comparison.
        internal static Mesh MakeBed(bool furrows)
        {
            var v=new List<Vector3>();var tris=new List<int>();
            var pigment=new List<Color32>();
            void Face(Vector3 a,Vector3 b,Vector3 c,Vector3 d)
            {
                int start=v.Count;
                v.AddRange(new[]{a,b,c,d});
                tris.AddRange(new[]{start,start+1,start+2,start,start+2,start+3});
                for(int corner=0;corner<4;corner++)pigment.Add(new Color32(255,255,255,255));
            }
            const float w=.531f,r=.083f;
            Vector2[] ring={new(-w+r,-w),new(-w,-w+r),new(-w,w-r),new(-w+r,w),new(w-r,w),new(w,w-r),new(w,-w+r),new(w-r,-w)};
            Vector3 P(Vector2 pt,float y,float scale)=>new(pt.x*scale,y,pt.y*scale);
            for(int i=0;i<8;i++){
                var a=ring[i];var b=ring[(i+1)%8];Face(Vector3.up*.067f,P(a,.067f,.94f),P(b,.067f,.94f),Vector3.up*.067f);
                Face(P(a,.01f,1),P(b,.01f,1),P(b,.067f,.94f),P(a,.067f,.94f));
            }
            if(furrows)for(int i=-1;i<=1;i++){
                float x=i*.27f;
                const float width=.062f;
                Face(new(x-width,.066f,-.41f),new(x-width,.066f,.41f),new(x,.094f,.39f),new(x,.094f,-.39f));
                Face(new(x,.094f,-.39f),new(x,.094f,.39f),new(x+width,.066f,.41f),new(x+width,.066f,-.41f));
            }
            var m=new Mesh{name=furrows?"Planted furrows":"Meadow square"};m.SetVertices(v);m.SetTriangles(tris,0);
            m.SetColors(pigment);m.RecalculateNormals();m.RecalculateBounds();return m;
        }
        static Mesh MakePlotSurface(bool cultivated, int ground, int trough, int crest)
        {
            // The cross section and its perimeter are a single surface. The channels at
            // x = +/- .135 remain at the wet-furrow shader's painted water level.
            float[] columns = { -.54f, -.45f, -.36f, -.27f, -.20f, -.135f, -.07f, 0,
                                 .07f, .135f, .20f, .27f, .36f, .45f, .54f };
            const int intervals = 10;
            int width = columns.Length;
            var vertices = new List<Vector3>();
            var tris = new List<int>();
            var tints = new List<Color>();
            var uv = new List<Vector2>();
            var roles = new List<Vector2>();
            Color Paint(int rgb) => new Color32((byte)(rgb >> 16),(byte)(rgb >> 8),(byte)rgb,255);
            Color earth=Paint(ground), low=Paint(trough), light=Paint(crest);
            int Vertex(Vector3 position, Color tint)
            {
                int index=vertices.Count;
                vertices.Add(position);
                tints.Add(tint);
                uv.Add(new Vector2(position.x,position.z)*2.05f);
                roles.Add(new Vector2(cultivated ? 7f : 0f,0));
                return index;
            }
            void Quad(int a,int b,int c,int d)
            {
                tris.Add(a);tris.Add(b);tris.Add(c);
                tris.Add(a);tris.Add(c);tris.Add(d);
            }

            for(int row=0;row<=intervals;row++)
            {
                float t=row/(float)intervals;
                float z=Mathf.Lerp(-.54f,.54f,t);
                float halfWidth=1-.15f*Mathf.Pow(Mathf.Abs(t*2-1),6);
                float ridgeEnvelope=Mathf.SmoothStep(0,1,Mathf.Min(t,1-t)*5.2f);
                for(int col=0;col<width;col++)
                {
                    float x=columns[col];
                    float wave=Mathf.Pow(.5f+.5f*Mathf.Cos(x/.27f*2*Mathf.PI),2);
                    float rise=wave*ridgeEnvelope*Mathf.SmoothStep(0,1,(.52f-Mathf.Abs(x))*12);
                    float wear=.006f*Mathf.Sin(29*z+23*x+4*row);
                    float height=cultivated ? .057f+.045f*rise+wear : .025f+wear;
                    float shift=.012f*Mathf.Sin(9*z)+.004f*Mathf.Sin(27*z+11*x);
                    float end=.009f*Mathf.Sin(29*x+2.3f);
                    float centre=(1-Mathf.Abs(x)/.54f)*(.7f+.15f*Mathf.Sin(19*z+4*x));
                    Color tint=Color.Lerp(low,earth,cultivated ? .42f+.26f*wave : .25f+centre);
                    tint=Color.Lerp(tint,light,cultivated ? rise*(.77f+wear*30) : .1f*centre);
                    Vertex(new Vector3(x*halfWidth+shift,height,z+end),tint);
                    if(row>0 && col>0)
                    {
                        int p=row*width+col;
                        Quad(p-width-1,p-1,p,p-width);
                    }
                }
            }

            void Skirt(int a,int b)
            {
                int c=Vertex(new Vector3(vertices[b].x,.006f,vertices[b].z),low);
                int d=Vertex(new Vector3(vertices[a].x,.006f,vertices[a].z),low);
                Quad(b,a,d,c);
            }
            int last=intervals*width;
            for(int i=0;i<width-1;i++)
            {
                Skirt(i+1,i);
                Skirt(last+i,last+i+1);
            }
            for(int i=0;i<intervals;i++)
            {
                Skirt(i*width,(i+1)*width);
                Skirt((i+2)*width-1,(i+1)*width-1);
            }
            var mesh=new Mesh{name=cultivated ? "Rounded cultivated furrows" : "Unturned ground"};
            mesh.SetVertices(vertices);mesh.SetTriangles(tris,0);mesh.SetColors(tints);
            mesh.SetUVs(0,uv);mesh.SetUVs(1,roles);mesh.RecalculateNormals();mesh.RecalculateBounds();
            return mesh;
        }

        public static Vector3 Center(int i)=>new(((i%4)-1.5f)*Spacing,0,((i/4)-1.5f)*Spacing);
        internal bool OnWorkedSoil(Vector3 position)
        {
            int cell = GridAt(position);
            return cell >= 0 && beds[cell].sharedMesh != soilMeshes[0];
        }

        public int GridAt(Vector3 p)
        {
            int x=Mathf.FloorToInt(p.x/Spacing+2),z=Mathf.FloorToInt(p.z/Spacing+2);
            return (uint)x<4 && (uint)z<4?z*4+x:-1;
        }
        public void Target(int i,bool reach)
        {
            if(i==lastTarget && reach==lastReach)return;
            lastTarget=i;lastReach=reach;cursor.gameObject.SetActive(i>=0);if(i<0)return;
            cursor.position=Center(i)+Vector3.up*.103f;
            foreach(var segment in corners) segment.GetComponent<Renderer>().sharedMaterial=Tint(reach?"fff2ab":"a7af91");
        }
        internal void SyncShippingSignal(FarmState state)
        {
            var pose = state.shipping.items != null && state.shipping.items.Count > 0 ? raisedSignalRotation : loweredSignalRotation;
            if (shippingSignal.localRotation != pose) shippingSignal.localRotation = pose;
        }

        internal Transform PlantAt(int cell) => plants[cell];
        internal Transform SeedMarkerAt(int cell) => seedMarkers[cell];

        void RefreshSeedMarker(int cell,string key)
        {
            var marker=seedMarkers[cell];
            if(marker && marker.name==key)return;
            if(marker)
            {
                marker.gameObject.SetActive(false);
                UnityEngine.Object.Destroy(marker.gameObject);
                seedMarkers[cell]=null;
            }
            if(string.IsNullOrEmpty(key))return;
            marker=Model(key,Center(cell)+new Vector3(.31f,.068f,-.36f));
            marker.GetComponentInChildren<MeshRenderer>().shadowCastingMode=ShadowCastingMode.Off;
            seedMarkers[cell]=marker;
        }

        // After Tend has transferred the produce, its existing mesh can finish the motion.
        internal void ReleaseHarvestedPlant(int cell)
        {
            Sprouts.Cancel(cell);
            plants[cell]=null;
            stages[cell]=default;
        }

        public void Refresh(FarmState state, bool beganNewDay=false)
        {
            if(beganNewDay)
            {
                Sprouts.Clear();
                Insects.Reset();
            }
            SyncShippingSignal(state);
            ChickenYard.Refresh(state);
            RefreshPastures(state);
            Aquarium.Refresh(state);
            irrigation.Refresh(state);
            foreach(var tree in orchardPlots)Orchard.SetFruitCount(tree.id,state.Remaining(tree.id));
            Awning.gameObject.SetActive(state.Open);
            ShelterLight.RefreshPlacement();
            bool raining=state.IsRainy;
            bool weatherChanged=raining!=weather.Visible;
            AruDryCap.gameObject.SetActive(!raining);
            AruRainHat.gameObject.SetActive(raining);
            weather.SetWeather(raining,state.Open);
            TrailWater.SetWeather(raining);
            RefreshGarden(state);
            RefreshWorkshopFinds(state);
            RefreshResidents(state, beganNewDay);
            RefreshSeason(state.day);
            HarborSceneLooks.SetRain(raining);
            ShoreReflection.SetDay(state.day);
            if(weatherChanged)RainChanged?.Invoke(raining);
            OrderBoard.gameObject.SetActive(state.Open);
            Receiving.Refresh(state);
            for(int i=0;i<beds.Length;i++){
                var p=state.plots[i];var c=state.Definition(p.crop);
                beds[i].sharedMesh=soilMeshes[p.tilled?(p.wet?2:1):0];
                beds[i].GetComponent<Renderer>().sharedMaterial=p.tilled ? (p.wet ? wetSoilPaint : soilPaint) : sodPaint;
                string stem=c?.PlantModel(p);
                seeds[i].SetActive(c!=null && stem==null);
                RefreshSeedMarker(i,stem==null?c?.seedMarker:null);
                var display = (stem, stem == null ? null : c.plantMaterial);
                if (stages[i] == display) continue;
                Sprouts.Cancel(i);
                var previous = plants[i];
                plants[i] = stem == null ? null : Model(stem,Center(i)+Vector3.up*.098f,1.27f,i*37,basePaint:PlantPaint(c.plantMaterial));
                stages[i] = display;
                if(beganNewDay && !previous && plants[i] && !p.plantRegrowing && !c.IsRipe(p))
                    Sprouts.Queue(i,plants[i]);
                if (previous)
                {
                    previous.gameObject.SetActive(false);
                    UnityEngine.Object.Destroy(previous.gameObject);
                }
            }
        }

        internal void RefreshSeason(int day)
        {
            HarborSceneLooks.SetSeason(day);
            var date = FarmCalendar.On(day);
            WinterSurface.SetDay(day, date);
            var phase = date.FlowerPhase;
            foreach (var plant in SeasonalBeds)
                plant.Apply(phase);
            foreach (var view in gardenViews.Values)
                view.plant?.Apply(phase);
        }

        internal void BlendFromShowcase(float playZoom)
        {
            SetZoom(playZoom);
            var eye=View.transform;
            cameraReturn=(eye.position,eye.rotation,View.orthographicSize,Time.unscaledTimeAsDouble);
        }

        public void Frame(Vector3 player,bool snap=false,Vector3? sideSubject=null,Vector3? fishingTarget=null,float sideZoom=3.8f)
        {
            if(farmerContact)farmerContact.position=new Vector3(player.x,GridAt(player)>=0?.102f:.048f,player.z);
            if (Cottage.Active)
            {
                cameraReturn = null;
                Cottage.WindowLight.SetFarmer(player);
                Cottage.Frame(snap, sideSubject, sideZoom);
                return;
            }
            var point=new Vector3(Mathf.Clamp(player.x*.49f,-2.8f,3.0f),.74f,Mathf.Clamp(player.z*.42f+1.38f,-1.4f,2.6f));
            if(snap)cameraReturn=null;
            float destinationZoom=sideSubject.HasValue ? Mathf.Min(zoom,sideZoom) : zoom;
            float playSize=snap || cameraReturn.HasValue
                ? destinationZoom : Mathf.Lerp(View.orthographicSize,destinationZoom,1-Mathf.Exp(-8*Time.deltaTime));
            // Keep the player and the current interaction visible at the chosen zoom.
            Vector3 farmer=player+Vector3.up*.9f;
            var tree=fishingTarget.HasValue ? null : PickableTreeNear(player);
            Vector3 a=farmer-point;
            float x=Vector3.Dot(a,ScreenRight),y=Vector3.Dot(a,ScreenUp);
            float minX=x,maxX=x,minY=y,maxY=y;
            void Include(Vector3 subject)
            {
                Vector3 rel = subject - point;
                float horizontal = Vector3.Dot(rel, ScreenRight);
                float vertical = Vector3.Dot(rel, ScreenUp);
                minX = Mathf.Min(minX, horizontal);
                maxX = Mathf.Max(maxX, horizontal);
                minY = Mathf.Min(minY, vertical);
                maxY = Mathf.Max(maxY, vertical);
            }
            if (tree != null)
            {
                Include(new Vector3(tree.x, 1.8f * tree.size, tree.z));
                for (int slot = 0; slot < Orchard.FruitSlots; slot++)
                    Include(Orchard.FruitPosition(tree.id, slot));
            }
            if (fishingTarget is Vector3 floatPoint) Include(floatPoint + Vector3.up * .1f);
            float hx=playSize*View.aspect*.68f;
            float right=FramingOffset(minX,maxX,-hx,hx,x);
            // The contextual action bar covers the lower centre. Frame the actual fruit centres above it.
            float low=playSize*(tree==null && !fishingTarget.HasValue ? -.64f : -.49f);
            float up=FramingOffset(minY,maxY,low,playSize*.64f,y);
            point+=ScreenRight*right+FloorForward*(up/Vector3.Dot(FloorForward,ScreenUp));
            if(sideSubject is Vector3 panelFocus)
                point=panelFocus-ScreenRight*(.39f*playSize*View.aspect);
            focus=snap?point:Vector3.Lerp(focus,point,1-Mathf.Exp(-5.4f*Time.deltaTime));
            var position=focus+CameraOffset;
            var rotation=GardenRotation;
            if(cameraReturn is { } from)
            {
                float t=(float)((Time.unscaledTimeAsDouble-from.started)/ShowcaseBlendSeconds);
                if(t>=1f)cameraReturn=null;
                else
                {
                    float blend=Mathf.SmoothStep(0f,1f,t);
                    position=Vector3.Lerp(from.position,position,blend);
                    rotation=Quaternion.Slerp(from.rotation,rotation,blend);
                    playSize=Mathf.Lerp(from.size,playSize,blend);
                }
            }
            View.orthographicSize=playSize;
            View.transform.SetPositionAndRotation(position,rotation);
        }
        static float FramingOffset(float minSubject,float maxSubject,float low,float high,float player)
        {
            float min=maxSubject-high,max=minSubject-low;
            return min<=max?Mathf.Clamp(0,min,max):player;
        }
        public bool GroundPointer(Vector2 screen,out Vector3 point)
        {
            var ray=View.ScreenPointToRay(screen);
            if(new Plane(Vector3.up,Vector3.zero).Raycast(ray,out var t)){point=ray.GetPoint(t);return true;}
            point=default;return false;
        }
    }
}
