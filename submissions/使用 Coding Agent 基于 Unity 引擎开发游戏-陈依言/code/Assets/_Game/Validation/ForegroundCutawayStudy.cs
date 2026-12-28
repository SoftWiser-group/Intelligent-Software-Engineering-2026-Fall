using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        IEnumerator CheckForegroundCutaway()
        {
            yield return null;
            var world = game.World;
            var camera = world.View;
            var foreground = world.Foreground;
            var actor = game.Player.GetComponentsInChildren<MeshRenderer>(true);
            var shadows = Array.ConvertAll(actor, renderer => renderer.shadowCastingMode);
            var covers=Array.FindAll(game.GetComponentsInChildren<MeshRenderer>(),renderer=>
                renderer.sharedMaterial && renderer.sharedMaterial.HasProperty(HarborForegroundCutaway.Occluder)
                && renderer.sharedMaterial.GetFloat(HarborForegroundCutaway.Occluder)>.5f);
            var coverShadows=Array.ConvertAll(covers,renderer=>renderer.shadowCastingMode);
            var timeScale=Time.timeScale;
            bool gameEnabled=game.enabled;
            bool foregroundEnabled=foreground.enabled;
            var crown=Shader.PropertyToID("_HarborCrownClock");
            var water=Shader.PropertyToID("_HarborStudyClock");
            float crownClock=Shader.GetGlobalFloat(crown), waterClock=Shader.GetGlobalFloat(water);
            float borderClock=Shader.GetGlobalFloat(HarborSceneLooks.BorderSeconds);
            var target=RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var reader=new Texture2D(target.width,target.height,TextureFormat.RGBA32,false,false);
            var request=new UniversalRenderPipeline.SingleCameraRequest {destination=target};

            Color32[] Capture(string name=null)
            {
                RenderPipeline.SubmitRenderRequest(camera,request);
                var previous=RenderTexture.active;
                try
                {
                    RenderTexture.active=target;
                    reader.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
                    if(name!=null && CaptureRequested(name))
                    {
                        Directory.CreateDirectory(shots);
                        File.WriteAllBytes(Path.Combine(shots,name+".jpg"),reader.EncodeToJPG(92));
                        Debug.Log($"SPROUT_STILL {name} size={target.width}x{target.height} frame={Time.frameCount}");
                    }
                    return reader.GetPixels32();
                }
                finally {RenderTexture.active=previous;}
            }

            Color32[] WithoutAvatar()
            {
                for(int i=0;i<actor.Length;i++)actor[i].shadowCastingMode=ShadowCastingMode.ShadowsOnly;
                try {return Capture();}
                finally {for(int i=0;i<actor.Length;i++)actor[i].shadowCastingMode=shadows[i];}
            }

            int Difference(Color32[] a,Color32[] b,RectInt? area=null,bool outside=false)
            {
                int sum=0;
                for(int i=0;i<a.Length;i++)
                {
                    if(area.HasValue && area.Value.Contains(new Vector2Int(i%target.width,i/target.width))==outside) continue;
                    if(Mathf.Max(Mathf.Abs(a[i].r-b[i].r),Mathf.Max(Mathf.Abs(a[i].g-b[i].g),Mathf.Abs(a[i].b-b[i].b)))>=8)sum++;
                }
                return sum;
            }

            RectInt Window()
            {
                var lower=camera.WorldToScreenPoint(game.Player.position+Vector3.up*.33f);
                var upper=camera.WorldToScreenPoint(game.Player.position+Vector3.up*1.32f);
                float pad=.89f*target.height/(2f*camera.orthographicSize)+4f;
                var min=new Vector2Int(Mathf.FloorToInt(Mathf.Min(lower.x,upper.x)-pad),
                    Mathf.FloorToInt(Mathf.Min(lower.y,upper.y)-pad));
                var max=new Vector2Int(Mathf.CeilToInt(Mathf.Max(lower.x,upper.x)+pad),
                    Mathf.CeilToInt(Mathf.Max(lower.y,upper.y)+pad));
                return new RectInt(min,max-min);
            }

            void CheckObstruction(string name,Vector3 position,MeshRenderer cover)
            {
                game.Warp(position);
                game.Player.rotation=Quaternion.Euler(0,160f,0);
                var region=Window();
                foreground.Apply(camera,game.Player.position,false);
                RenderPipeline.SubmitRenderRequest(camera,request);
                var blocked=Capture($"Foreground-{name}-Off");
                int blockedCount=Difference(blocked,WithoutAvatar(),region);

                foreground.Apply(camera,game.Player.position,true);
                Need(foreground.ActiveCount>0,"the masked view found no foreground "+name);
                var readable=Capture($"Foreground-{name}-On");
                int readableCount=Difference(readable,WithoutAvatar(),region);
                int outside=Difference(blocked,readable,region,outside:true);
                int repeat=Difference(readable,Capture());

                foreground.Apply(camera,game.Player.position,false);
                Need(cover && Array.IndexOf(covers,cover)>=0,"missing foreground renderer "+name);
                for(int i=0;i<covers.Length;i++)covers[i].shadowCastingMode=ShadowCastingMode.ShadowsOnly;
                int reference;
                try {reference=Difference(Capture(),WithoutAvatar(),region);}
                finally {for(int i=0;i<covers.Length;i++)covers[i].shadowCastingMode=coverShadows[i];}
                int restored=Difference(blocked,Capture());
                Debug.Log($"SPROUT_FOREGROUND_PIXELS view={name} off={blockedCount} on={readableCount} unoccluded={reference} outside={outside} repeat={repeat} restored={restored} screen={target.width}x{target.height}");
                Need(reference>500 && blockedCount<reference*.87f && readableCount>=reference*.88f
                    && readableCount-blockedCount>220 && outside<=8 && repeat<=8 && restored<=8,
                    "foreground did not uncover the avatar cleanly in "+name);
            }

            try
            {
                Need(RenderPipeline.SupportsRenderRequest(camera,request),"missing URP camera readback");
                game.enabled=false;
                foreground.enabled=false;
                Time.timeScale=0;
                Shader.SetGlobalFloat(crown,2.25f);
                Shader.SetGlobalFloat(water,2.25f);
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds,2.25f);
                game.SelectSceneLook("storybook",false);
                world.SetZoom(3.4f);

                var tree=Array.Find(game.State.trees,spec=>spec.id=="west-lawn");
                var canopy=world.Orchard.RendererFor(tree.id);
                world.Orchard.SetFruitCount(tree.id,world.Orchard.FruitSlots);
                var orchardSpot=new Vector3(tree.x+.72f,0,tree.z-.85f);
                CheckObstruction("Orchard",orchardSpot,canopy);

                var cottage=game.transform.Find("Cottage").GetComponentInChildren<MeshRenderer>();
                CheckObstruction("Cottage",new Vector3(-4.62f,0,4.94f),cottage);

                game.Warp(new Vector3(.35f,0,-.10f));
                foreground.Apply(camera,game.Player.position,false);
                RenderPipeline.SubmitRenderRequest(camera,request);
                var clean=Capture();
                foreground.Apply(camera,game.Player.position,true);
                int unneeded=foreground.ActiveCount;
                int field=Difference(clean,Capture());
                Debug.Log($"SPROUT_FOREGROUND_OPEN candidates={unneeded} changed={field}");
                Need(unneeded==0 && field<=8,"the open crop lane enabled the foreground pass or changed pixels");

                game.Warp(orchardSpot);
                var filter=canopy.GetComponent<MeshFilter>();
                int originalMode=world.Orchard.Mode;
                int originalLayer=canopy.gameObject.layer, culling=camera.cullingMask;
                try
                {
                    camera.cullingMask=1<<30;
                    canopy.gameObject.layer=30;
                    for(int mode=0;mode<HarborOrchard.Labels.Length;mode++)
                    {
                        world.Orchard.SetMode(mode);
                        var mesh=filter.sharedMesh;
                        try
                        {
                            filter.sharedMesh=world.Orchard.FruitMesh(0);
                            Vector3 center=world.Orchard.FruitPosition(tree.id,0);
                            Vector3 behind=center+camera.transform.forward*.6f-Vector3.up*.79f;
                            foreground.Apply(camera,behind,false);
                            RenderPipeline.SubmitRenderRequest(camera,request);
                            var clearFruit=Capture();
                            canopy.enabled=false;
                            int pixels;
                            try {pixels=Difference(clearFruit,Capture());}
                            finally {canopy.enabled=true;}
                            foreground.Apply(camera,behind,true);
                            int changed=Difference(clearFruit,Capture());
                            Need(pixels>100 && foreground.ActiveCount>0 && changed<=2,
                                "a pickable fruit received the cutaway in crown mode "+mode);
                            Debug.Log($"SPROUT_FOREGROUND_FRUIT mode={mode} visible={pixels} changed={changed}");
                        }
                        finally {filter.sharedMesh=mesh;foreground.Apply(camera,game.Player.position,false);}
                    }
                }
                finally
                {
                    world.Orchard.SetMode(originalMode);
                    canopy.gameObject.layer=originalLayer;
                    camera.cullingMask=culling;
                }
                if(HarborGame.Flag("-harbor-foreground-timing"))yield return MeasureForeground(camera,foreground);
            }
            finally
            {
                foreground.Apply(camera,game.Player.position,false);
                foreground.enabled=foregroundEnabled;
                game.enabled=gameEnabled;
                Time.timeScale=timeScale;
                Shader.SetGlobalFloat(crown,crownClock);
                Shader.SetGlobalFloat(water,waterClock);
                Shader.SetGlobalFloat(HarborSceneLooks.BorderSeconds,borderClock);
                RenderTexture.ReleaseTemporary(target);
                Destroy(reader);
            }
        }

        IEnumerator MeasureForeground(Camera camera,HarborForegroundCutaway foreground)
        {
            const int pairs=5, warmup=14, samples=42;
            int frameRate=Application.targetFrameRate, vsync=QualitySettings.vSyncCount;
            var frames=new FrameTiming[1];
            var lower=new double[2];
            var deltas=new List<double>(pairs);
            IEnumerator Read(bool active)
            {
                foreground.Apply(camera,game.Player.position,active);
                for(int i=0;i<warmup;i++){FrameTimingManager.CaptureFrameTimings();yield return null;}
                ulong stamp=FrameTimingManager.GetLatestTimings(1,frames)>0?frames[0].frameStartTimestamp:0;
                int available=0;
                double sum=0;
                for(int i=0;i<samples;i++)
                {
                    FrameTimingManager.CaptureFrameTimings();
                    yield return null;
                    if(FrameTimingManager.GetLatestTimings(1,frames)==0 || frames[0].frameStartTimestamp<=stamp
                        || !(frames[0].gpuFrameTime>0) || double.IsInfinity(frames[0].gpuFrameTime)) continue;
                    stamp=frames[0].frameStartTimestamp;
                    sum+=frames[0].gpuFrameTime;
                    available++;
                }
                Need(available>=samples/2,"GPU timings unavailable for foreground");
                lower[active?1:0]=sum/available;
            }
            try
            {
                Application.targetFrameRate=-1;
                QualitySettings.vSyncCount=0;
                var pipeline=(UniversalRenderPipelineAsset)GraphicsSettings.currentRenderPipeline;
                Debug.Log($"SPROUT_FOREGROUND_TIMING_DEVICE gpu={SystemInfo.graphicsDeviceName} api={SystemInfo.graphicsDeviceType} scale={pipeline.renderScale:F2} msaa={pipeline.msaaSampleCount} screen={Screen.width}x{Screen.height}");
                for(int i=0;i<pairs;i++)
                {
                    bool activeFirst=i%2==1;
                    yield return Read(activeFirst);
                    yield return Read(!activeFirst);
                    double delta=lower[1]-lower[0];
                    deltas.Add(delta);
                    Debug.Log(FormattableString.Invariant($"SPROUT_FOREGROUND_TIMING_PAIR pair={i+1} firstOn={activeFirst} offMs={lower[0]:F4} onMs={lower[1]:F4} deltaMs={delta:F4}"));
                }
                deltas.Sort();
                Debug.Log(FormattableString.Invariant($"SPROUT_FOREGROUND_TIMING pairs={pairs} medianMs={deltas[deltas.Count/2]:F4} minMs={deltas[0]:F4} maxMs={deltas[^1]:F4}"));
            }
            finally
            {
                Application.targetFrameRate=frameRate;
                QualitySettings.vSyncCount=vsync;
            }
        }
    }
}
