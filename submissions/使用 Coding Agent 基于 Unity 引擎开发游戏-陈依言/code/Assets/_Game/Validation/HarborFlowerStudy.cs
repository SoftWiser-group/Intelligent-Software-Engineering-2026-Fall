using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal sealed class HarborFlowerStudy : MonoBehaviour
    {
        HarborGame game;
        Camera eye;
        HarborWorld world;
        string path;
        readonly StringBuilder images = new("shot,frame,active_models,triangles,changed_pixels_vs_clear_spring,threshold\n");
        readonly StringBuilder performance = new("pair,enabled_first,off_gpu_ms,on_gpu_ms,on_minus_off_ms,off_frames,on_frames\n");

        IEnumerator Start()
        {
            var check = Run();
            for (;;)
            {
                bool more;
                try { more = check.MoveNext(); }
                catch (Exception error)
                {
                    Debug.LogException(error);
                    Application.Quit(2);
                    yield break;
                }
                if (!more) break;
                yield return check.Current;
            }
            Debug.Log($"SPROUT_FLOWER_STUDY_VERIFIED screen={Screen.width}x{Screen.height}");
            Application.Quit(0);
        }

        IEnumerator Run()
        {
            Require(Screen.width==1600 && Screen.height==900,"Use a 1600x900 player window");
            game = GetComponent<HarborGame>();
            Require(game.IsMarketSlice,"Start from the in-memory market slice");
            world = game.World;
            eye = world.View;
            path = HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath,"harbor-flower-study");
            Directory.CreateDirectory(path);

            game.enabled = false;
            Time.timeScale = 0;
            GameObject.Find("Harbor HUD").GetComponent<Canvas>().enabled = false;
            Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds,2.25f);
            Shader.SetGlobalFloat("_HarborStudyClock",2.25f);
            Shader.SetGlobalFloat("_HarborCrownClock",2.25f);
            world.Target(-1,false);
            var boxPosition = game.State.FindGarden(GardenCatalog.Planter, true).position;
            var calendar = new[] {28,30,57,85};
            var names = new[] {"spring","summer","autumn","winter"};
            SetDay(28);
            yield return null;

            var target = RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(target.width,target.height,TextureFormat.RGBA32,false);
            try
            {
                int frame = Time.frameCount;
                foreach (bool close in new[] {false,true})
                {
                    Frame(close,boxPosition);
                    string view = close ? "box" : "farm";
                    SetDay(28);
                    var spring = Capture(view+"-spring",target,reader);
                    Record(view+"-spring",0);
                    SetDay(30);
                    // Keep the summer light and grass, but hold the new flower geometry at spring.
                    foreach (var plant in Plants()) plant.Apply(FarmCalendar.On(28).FlowerPhase);
                    Record(view+"-summer-color-only",Difference(spring,Capture(view+"-summer-color-only",target,reader)));
                    SetDay(30);
                    int changed = Difference(spring,Capture(view+"-summer",target,reader));
                    Require(changed>1000,"The summer bloom never reached this camera");
                    Record(view+"-summer",changed);
                    for (int season=2;season<calendar.Length;season++)
                    {
                        SetDay(calendar[season]);
                        Record(view+"-"+names[season],Difference(spring,Capture(view+"-"+names[season],target,reader)));
                    }
                    SetDay(29);
                    Record(view+"-summer-rain",Difference(spring,Capture(view+"-summer-rain",target,reader)));
                    SetDay(28);
                    Require(spring.SequenceEqual(Capture(null,target,reader)),"Returning to spring left a different rendered frame");
                }
                Require(Time.frameCount==frame,"Season captures must share a simulation frame");
            }
            finally
            {
                Destroy(reader);
                RenderTexture.ReleaseTemporary(target);
            }
            File.WriteAllText(Path.Combine(path,"frames.csv"),images.ToString());

            SetDay(30);
            Frame(false,boxPosition);
            QualitySettings.vSyncCount = 0;
            Application.targetFrameRate = -1;
            var meshes = Plants().Select(plant=>plant.Visible).ToArray();
            var timing = new FrameTiming[1];
            for (int pair=0;pair<4;pair++)
            {
                var medians = new double[2];
                var counts = new int[2];
                bool firstOn = pair%2==1;
                for(int order=0;order<2;order++)
                {
                    bool on = order==0 ? firstOn : !firstOn;
                    foreach (var mesh in meshes) mesh.enabled = on;
                    for (int warm=0;warm<24;warm++)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        yield return null;
                    }
                    ulong last = FrameTimingManager.GetLatestTimings(1,timing)>0 ? timing[0].frameStartTimestamp : 0;
                    var samples = new List<double>(48);
                    for (int sample=0;sample<48;sample++)
                    {
                        FrameTimingManager.CaptureFrameTimings();
                        yield return null;
                        if (FrameTimingManager.GetLatestTimings(1,timing)==0) continue;
                        var current=timing[0];
                        if (current.frameStartTimestamp<=last || !(current.gpuFrameTime>0) || !double.IsFinite(current.gpuFrameTime)) continue;
                        last=current.frameStartTimestamp;
                        samples.Add(current.gpuFrameTime);
                    }
                    samples.Sort();
                    int slot=on ? 1 : 0, n=samples.Count;
                    counts[slot] = n;
                    medians[slot] = n>0 ? (samples[(n-1)/2]+samples[n/2])*.5 : double.NaN;
                }
                performance.AppendLine(FormattableString.Invariant($"{pair+1},{firstOn},{medians[0]:F4},{medians[1]:F4},{medians[1]-medians[0]:F4},{counts[0]},{counts[1]}"));
            }
            foreach (var mesh in meshes) mesh.enabled = true;
            File.WriteAllText(Path.Combine(path,"timings.csv"),performance.ToString());
            var settings=(UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
            File.WriteAllText(Path.Combine(path,"device.txt"),FormattableString.Invariant(
                $"{SystemInfo.graphicsDeviceName}\n{SystemInfo.graphicsDeviceType}\nUnity {Application.unityVersion}\nscale={settings.renderScale:F2}\n1600x900\n"));

            var planter = game.State.FindGarden(GardenCatalog.Planter, true);
            var definition = planter.Definition;
            var old = world.GardenPlant(planter).Visible;
            game.Hud.Open(ScreenPanel.Bag);
            game.RecallGardenFromBag(definition);
            Require(!planter.placed && world.GardenPlant(planter)==null &&
                !old.gameObject.activeInHierarchy,"The stored box still rendered a plant");
            game.Hud.Open(ScreenPanel.Bag);
            game.BeginGardenPlacement(definition);
            game.AimGarden(new Vector3(1.10f, 0, -4.60f));
            var preview=game.GetComponentsInChildren<MeshRenderer>().Single(renderer=>
                renderer.enabled && renderer.name=="SummerBloom" && UnderBox(renderer.transform));
            var at=new Vector3(1.10f,0,-4.60f);
            Require(game.PlaceGarden(at) && planter.placed && !preview.gameObject.activeInHierarchy,
                "The summer preview did not become a placed planter");
            var committedPosition = planter.position;
            game.Reload();
            var loaded = game.State.FindGarden(GardenCatalog.Planter, true);
            Require(game.State.day==30 && loaded != null && loaded.position==committedPosition &&
                world.GardenPlant(loaded).Visible.name=="SummerBloom","Reloading changed the box, its position, or its season");
            Debug.Log($"SPROUT_FLOWER_BOX phases=4 preview=true moved=true saved=true summerRainAndClearSame=true");
        }

        void SetDay(int day)
        {
            game.State.day = day;
            world.Refresh(game.State);
            var date=FarmCalendar.On(day);
            Require(world.RainVisible==date.Rain,"Unexpected weather for date "+day);
            foreach(var plant in Plants())
            {
                Require(plant.Visible && plant.Visible.enabled && plant.Visible.name==date.FlowerPhase,
                    "Unexpected visual phase on date "+day);
                var parts=plant.Visible.transform.parent.GetComponentsInChildren<MeshRenderer>();
                Require(parts.Count(renderer=>renderer.enabled)==1,"Season switch left overlapping flower meshes");
            }
        }

        IEnumerable<HarborSeasonalPlant> Plants()
        {
            foreach(var plant in world.SeasonalBeds)yield return plant;
            var planter = world.GardenPlant(game.State.FindGarden(GardenCatalog.Planter, true));
            Require(planter!=null,"Missing moveable planter");
            yield return planter;
        }

        static bool UnderBox(Transform node)
        {
            for (;node;node=node.parent)
                if(node.name=="FlowerBox")return true;
            return false;
        }

        void Frame(bool close,Vector3 box)
        {
            var focus=close ? box+new Vector3(.38f,.49f,.13f) : new Vector3(-.13f,.84f,.65f);
            var offset=(close ? new Vector3(.52f,.70f,-1f) : new Vector3(6.4f,12.5f,-15f)).normalized;
            eye.transform.SetPositionAndRotation(focus+offset*(close ? 12f : 20f),Quaternion.LookRotation(-offset));
            eye.orthographicSize=close ? 1.39f : 4.95f;
        }

        Color32[] Capture(string name,RenderTexture target,Texture2D reader)
        {
            var request=new UniversalRenderPipeline.SingleCameraRequest {destination=target};
            Require(RenderPipeline.SupportsRenderRequest(eye,request),"Camera cannot capture fixed comparisons");
            RenderPipeline.SubmitRenderRequest(eye,request);
            var previous=RenderTexture.active;
            try
            {
                RenderTexture.active=target;
                reader.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
                reader.Apply(false);
                if(name!=null)File.WriteAllBytes(Path.Combine(path,name+".jpg"),reader.EncodeToJPG(93));
                return reader.GetPixels32();
            }
            finally {RenderTexture.active=previous;}
        }

        void Record(string shot,int changes)
        {
            var visible=Plants().Select(plant=>plant.Visible).Where(renderer=>renderer.enabled).ToArray();
            long tris=visible.Sum(renderer=>(long)renderer.GetComponent<MeshFilter>().sharedMesh.GetIndexCount(0)/3);
            images.AppendLine($"{shot},{Time.frameCount},{visible.Length},{tris},{changes},12");
        }

        static int Difference(Color32[] first,Color32[] second)
        {
            int changed=0;
            for(int i=0;i<first.Length;i++)
            {
                var a=first[i];
                var b=second[i];
                if(Math.Abs(a.r-b.r)>=12 || Math.Abs(a.g-b.g)>=12 || Math.Abs(a.b-b.b)>=12)changed++;
            }
            return changed;
        }

        static void Require(bool condition,string message)
        {
            if(!condition)throw new InvalidOperationException(message);
        }
    }
}
