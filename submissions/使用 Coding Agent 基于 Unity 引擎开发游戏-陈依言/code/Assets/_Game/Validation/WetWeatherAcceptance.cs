using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const float RainExposure = 2.25f;
        const int RainVisibleDelta = 4;
        static readonly int RainStudyClock = Shader.PropertyToID("_HarborStudyClock");
        static readonly int RainStudyCrownClock = Shader.PropertyToID("_HarborCrownClock");

        void RainSurfaceStudy(int wetCell, int grassCell)
        {
            var weather = game.GetComponentInChildren<HarborWeatherVisuals>();
            var river = game.transform.Find("River").GetComponent<MeshRenderer>();
            var camera = game.World.View;
            var pose = camera.transform;
            Vector3 originalPosition = pose.position;
            Quaternion originalRotation = pose.rotation;
            float originalZoom = camera.orthographicSize;
            float oldTime = Shader.GetGlobalFloat(RainStudyClock), oldCrown = Shader.GetGlobalFloat(RainStudyCrownClock);
            float oldRipple = Shader.GetGlobalFloat(HarborSceneLooks.RainRipple);
            float oldFurrow = Shader.GetGlobalFloat(HarborSceneLooks.WetFurrowDetail);
            bool oldRunoff = weather.RunoffEnabled;
            string previousLook = HarborSceneLooks.Current.id;
            Need(weather.Visible && oldRunoff && weather.RunoffCount>0 && oldRipple==1,
                "rain did not enable river and roof response");

            int width = Screen.width, height = Screen.height;
            var target = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32, RenderTextureReadWrite.sRGB);
            var image = new Texture2D(width, height, TextureFormat.RGBA32, false, false);
            var request = new UniversalRenderPipeline.SingleCameraRequest{destination=target};
            var previousTarget = RenderTexture.active;

            void Aim(Vector3 focus, Vector3 offset, float zoom)
            {
                pose.SetPositionAndRotation(focus + offset, Quaternion.LookRotation(-offset));
                camera.orthographicSize = zoom;
            }

            Color32[] Read(string name=null)
            {
                RenderPipeline.SubmitRenderRequest(camera, request);
                RenderTexture.active = target;
                image.ReadPixels(new Rect(0,0,width,height),0,0,false);
                if(name!=null && CaptureRequested(name))
                {
                    Directory.CreateDirectory(shots);
                    File.WriteAllBytes(Path.Combine(shots,name+".jpg"),image.EncodeToJPG(93));
                    Debug.Log($"SPROUT_STILL {name} size={width}x{height} frame={Time.frameCount}");
                }
                return image.GetPixels32();
            }

            Rect PlotRect(int cell)
            {
                var center = HarborWorld.Center(cell);
                Vector2 min=float.PositiveInfinity*Vector2.one, max=float.NegativeInfinity*Vector2.one;
                for(int i=0;i<4;i++)
                {
                    Vector2 pixel=camera.WorldToScreenPoint(center+new Vector3((i%2*2-1)*.45f,.067f,(i/2*2-1)*.45f));
                    min=Vector2.Min(min,pixel);max=Vector2.Max(max,pixel);
                }
                return Rect.MinMaxRect(min.x,min.y,max.x,max.y);
            }

            try
            {
                Need(RenderPipeline.SupportsRenderRequest(camera,request),"URP cannot read the rain study camera");
                game.SelectSceneLook("wuthering",false);
                Shader.SetGlobalFloat(RainStudyClock,RainExposure);
                Shader.SetGlobalFloat(RainStudyCrownClock,RainExposure);

                Aim(new(9,0,1.1f),new(0,12,-15),3.65f);
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple,0);
                var bankOff=Read("64-RainBankOff");
                river.enabled=false;
                var noRiver=Read();
                river.enabled=true;
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple,1);
                var bankOn=Read("65-RainBankOn");
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple,0);
                var bankRestore=Read();

                Shader.SetGlobalFloat(RainStudyClock,RainExposure+.24f);
                var nextOff=Read();
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple,1);
                var nextOn=Read();
                Shader.SetGlobalFloat(RainStudyClock,RainExposure);
                int waterPixels=0, ringPixels=0, dryLeak=0, motionPixels=0, restore=0;
                for(int i=0;i<bankOn.Length;i++)
                {
                    bool water=RainDelta(bankOff[i],noRiver[i])>=2;
                    if(water)waterPixels++;
                    bool ring=RainDelta(bankOff[i],bankOn[i])>=RainVisibleDelta;
                    if(ring)
                    {
                        if(water)ringPixels++;
                        else dryLeak++;
                    }
                    if(water && ring!=(RainDelta(nextOff[i],nextOn[i])>=RainVisibleDelta))motionPixels++;
                    restore=Math.Max(restore,RainDelta(bankOff[i],bankRestore[i]));
                }

                Shader.SetGlobalFloat(RainStudyClock,1.70f);
                var market=game.World.Awning.position;
                Aim(market+new Vector3(0,1.20f,-.06f),new Vector3(.42f,.29f,-1)*5,1.85f);
                weather.SetRunoff(false);
                var eaveOff=Read("66-EavesOff");
                weather.SetRunoff(true);
                var eaveOn=Read("67-EavesOn");
                weather.SetRunoff(false);
                restore=Math.Max(restore,MaxRainDelta(eaveOff,Read()));
                weather.SetRunoff(true);

                Aim(game.World.Door+new Vector3(.2f,1.12f,1.3f),new Vector3(-.48f,.34f,-1)*5,2.45f);
                weather.SetRunoff(false);
                var cottageOff=Read();
                weather.SetRunoff(true);
                var cottageOn=Read();

                Aim((HarborWorld.Center(wetCell)+HarborWorld.Center(grassCell))*.5f,
                    new(4.4f,9,-11),1.84f);
                Rect wetBed=PlotRect(wetCell);
                Vector2 untouched= camera.WorldToScreenPoint(HarborWorld.Center(grassCell)+Vector3.up*.067f);
                Rect dryCenter=new(untouched.x-18,untouched.y-12,36,24);
                Shader.SetGlobalFloat(HarborSceneLooks.WetFurrowDetail,0);
                var soilOff=Read("68-FurrowsOff");
                Shader.SetGlobalFloat(HarborSceneLooks.WetFurrowDetail,1);
                var soilOn=Read("69-FurrowsOn");
                int soilPixels=0, soilLeak=0;
                for(int i=0;i<soilOn.Length;i++)
                {
                    if(RainDelta(soilOff[i],soilOn[i])<RainVisibleDelta)continue;
                    Vector2 pixel=new(i%width,i/width);
                    if(wetBed.Contains(pixel))soilPixels++;
                    if(dryCenter.Contains(pixel))soilLeak++;
                }
                int eavePixels=CountRainDelta(eaveOff,eaveOn), cottagePixels=CountRainDelta(cottageOff,cottageOn);
                int runoffPoints=weather.RunoffCount;
                weather.SetWeather(true,false);
                int withoutStall=weather.RunoffCount;
                weather.SetWeather(true,game.State.Open);
                Need(withoutStall>0 && withoutStall<runoffPoints,"a closed stall still shed water or the cottage stopped");
                Debug.Log($"SPROUT_WET_SURFACES river={waterPixels} rings={ringPixels} moved={motionPixels} land={dryLeak} eaves={eavePixels} cottage={cottagePixels} runoff={runoffPoints} closed={withoutStall} furrows={soilPixels} drySoil={soilLeak} restore={restore} screen={width}x{height}");
                Need(ringPixels>100 && motionPixels>ringPixels/5 && dryLeak<=2 && restore<=1
                    && eavePixels>35 && cottagePixels>35 && soilPixels>50 && soilLeak==0,
                    "rain response was invisible, changed a dry surface, or failed to restore");

                TrailSurfaceStudy(Aim,Read,camera);
            }
            finally
            {
                pose.SetPositionAndRotation(originalPosition,originalRotation);
                camera.orthographicSize=originalZoom;
                game.SelectSceneLook(previousLook,false);
                river.enabled=true;
                weather.SetRunoff(oldRunoff);
                Shader.SetGlobalFloat(RainStudyClock,oldTime);
                Shader.SetGlobalFloat(RainStudyCrownClock,oldCrown);
                Shader.SetGlobalFloat(HarborSceneLooks.RainRipple,oldRipple);
                Shader.SetGlobalFloat(HarborSceneLooks.WetFurrowDetail,oldFurrow);
                RenderTexture.active=previousTarget;
                RenderTexture.ReleaseTemporary(target);
                Destroy(image);
            }
        }

        void TrailSurfaceStudy(Action<Vector3,Vector3,float> aim, Func<string,Color32[]> read, Camera camera)
        {
            var trail=game.World.TrailWater;
            var center=trail.Center("cottage");
            Vector3 grass=center+new Vector3(1.33f,.003f,-.15f);
            Vector3 stone=new(-5.00f,.094f,-.192f);
            Need(trail.Raining && trail.Count>0,"rain left the trail dry");
            aim(center+new Vector3(-.05f,0,.10f),new Vector3(.9f,5.0f,-6.0f),1.73f);
            var grassPixel=camera.WorldToScreenPoint(grass);
            var stonePixel=camera.WorldToScreenPoint(stone);
            Vector3 footSite=center+Vector3.right*.10f;
            var footPixel=camera.WorldToScreenPoint(footSite);

            int DeltaNear(Color32[] a, Color32[] b, Vector3 site, int radius)
            {
                int count=0, width=Screen.width;
                int x=(int)site.x,y=(int)site.y;
                Need(site.z>0 && x>=radius && y>=radius && x+radius<width && y+radius<Screen.height,
                    "trail sample fell outside the camera");
                for(int v=y-radius;v<=y+radius;v++)
                    for(int u=x-radius;u<=x+radius;u++)
                        if(RainDelta(a[v*width+u],b[v*width+u])>=RainVisibleDelta)count++;
                return count;
            }

            const float hitTime=RainExposure, age=.18f;
            float priorClock=Shader.GetGlobalFloat(RainStudyClock);
            float priorWetness=Shader.GetGlobalFloat(HarborTrailWater.Wetness);
            try
            {
                trail.ClearContacts();
                Shader.SetGlobalFloat(RainStudyClock,hitTime+age);
                Shader.SetGlobalFloat(HarborTrailWater.Wetness,0);
                var dry=read(null);
                Shader.SetGlobalFloat(HarborTrailWater.Wetness,1);
                Shader.SetGlobalFloat(HarborTrailWater.BasinCount,0);
                var damp=read("82-TrailDamp");
                Shader.SetGlobalFloat(HarborTrailWater.BasinCount,trail.Count);
                var pool=read("83-TrailPools");

                Need(!trail.LandStep(grass,hitTime) && trail.LandStep(footSite,hitTime),
                    "rain accepted a grass step or rejected a foot inside the puddle");
                var step=read("84-TrailStep");
                trail.ClearContacts();
                int restore=MaxRainDelta(pool,read(null));
                int dampPixels=CountRainDelta(dry,damp), poolPixels=CountRainDelta(damp,pool);
                int stepPixels=CountRainDelta(pool,step);
                int nearStep=DeltaNear(pool,step,footPixel,90);
                int grassPixels=DeltaNear(dry,step,grassPixel,12), stonePixels=DeltaNear(dry,step,stonePixel,7);
                Need(dampPixels>500 && poolPixels>250 && stepPixels>40 && nearStep==stepPixels &&
                    grassPixels==0 && stonePixels==0 && restore<=1,
                    "trail wetness leaked onto another surface, the boot ripple was absent or it did not reset");
                Debug.Log($"SPROUT_TRAIL_WATER pools={trail.Count} damp={dampPixels} basinPixels={poolPixels} step={stepPixels} grass={grassPixels} stone={stonePixels} restore={restore} screen={Screen.width}x{Screen.height}");
            }
            finally
            {
                trail.ClearContacts();
                Shader.SetGlobalFloat(HarborTrailWater.Wetness,priorWetness);
                Shader.SetGlobalFloat(HarborTrailWater.BasinCount,trail.Count);
                Shader.SetGlobalFloat(RainStudyClock,priorClock);
            }
        }

        static int RainDelta(Color32 a, Color32 b) =>
            Math.Max(Math.Abs(a.r-b.r),Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));

        static int CountRainDelta(Color32[] a, Color32[] b)
        {
            int count=0;
            for(int i=0;i<a.Length;i++)if(RainDelta(a[i],b[i])>=RainVisibleDelta)count++;
            return count;
        }

        static int MaxRainDelta(Color32[] a, Color32[] b)
        {
            int maximum=0;
            for(int i=0;i<a.Length;i++)maximum=Math.Max(maximum,RainDelta(a[i],b[i]));
            return maximum;
        }
    }
}
