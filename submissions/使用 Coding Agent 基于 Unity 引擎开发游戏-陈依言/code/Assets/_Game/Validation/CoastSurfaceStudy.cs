using System;
using System.Collections;
using System.IO;
using System.Linq;
using System.Text;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal sealed class CoastSurfaceStudy : MonoBehaviour
    {
        static readonly int Surface = Shader.PropertyToID("_HarborLookSurfaceLight");
        static readonly int WaterTime = Shader.PropertyToID("_HarborStudyClock");
        static readonly int LeafTime = Shader.PropertyToID("_HarborCrownClock");
        static readonly string[] Channels = { "cloud", "character", "river", "finish" };
        readonly StringBuilder rows = new("part,disabled,frame,masked_pixels,max_delta,changed_ge4,mean_abs_rgb,on_luma_p10,on_luma_p90,off_luma_p10,off_luma_p90,restored_max,pass\n");
        HarborGame game;
        Camera eye;
        RenderTexture target;
        Texture2D reader;
        string folder;
        bool success = true;

        [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.AfterSceneLoad)]
        static void Attach()
        {
            if(HarborGame.Flag("-harbor-coast-study"))
                FindAnyObjectByType<HarborGame>().gameObject.AddComponent<CoastSurfaceStudy>();
        }

        IEnumerator Start()
        {
            yield return null;
            folder=HarborGame.Arg("-harbor-stills") ?? Path.Combine(Application.temporaryCachePath,"harbor-coast-study");
            Directory.CreateDirectory(folder);
            game=GetComponent<HarborGame>();
            game.enabled=false;
            eye=game.World.View;
            var pose=eye.transform;
            var originalPosition=pose.position; var originalRotation=pose.rotation;
            float zoom=eye.orthographicSize;
            var originalLook=HarborSceneLooks.Current.id;
            var playerPosition=game.Player.position;
            bool wasStylized=HarborLighting.Stylized;
            float leaf=Shader.GetGlobalFloat(LeafTime), water=Shader.GetGlobalFloat(WaterTime);
            var active=RenderTexture.active;
            Transform sprinkler=null;
            try
            {
                if(game.State.IsRainy || !game.SelectSceneLook("wuthering",false))
                    throw new InvalidOperationException("Coastal study requires a clear new farm with the coastal preset");
                Shader.SetGlobalFloat(WaterTime,2.25f);
                Shader.SetGlobalFloat(LeafTime,2.25f);
                var authored=Shader.GetGlobalVector(Surface);
                if(Mathf.Min(Mathf.Min(authored.x,authored.y),Mathf.Min(authored.z,authored.w))<=0)
                    throw new InvalidOperationException("Missing coastal component");
                target=RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
                reader=new Texture2D(target.width,target.height,TextureFormat.RGBA32,false);
                var soil=game.World.PlotSurface(11).GetComponent<Renderer>();
                // A sunlit field edge under the passing cloud gives the backlit cheek a measurable fill.
                game.Warp(new Vector3(2.7f,0,-.2f));
                var farmer=game.Player.Find("Farmer");
                var face=farmer.GetComponentsInChildren<MeshRenderer>().First(r=>r.name=="FarmerHead");
                var river=GameObject.Find("River").GetComponent<Renderer>();
                sprinkler=game.World.Model("FieldSprinkler",HarborWorld.Center(5)+Vector3.up*.095f);
                var fitting=sprinkler.GetComponentInChildren<MeshRenderer>();
                try
                {
                    // Each named point is on the shipping mesh. Hide that renderer for one capture
                    // and keep only pixels inside the projected sample which actually change.
                    Study(0,"soil",soil,HarborWorld.Center(11)+Vector3.up*.07f,new Vector3(.24f,1,-.50f),.75f,.21f,authored);
                    var facePoint=farmer.TransformPoint(new Vector3(.065f,1.105f,.238f));
                    Study(1,"cheek",face,facePoint,farmer.forward+Vector3.up*.06f,.47f,.042f,authored);
                    Study(2,"river",river,new Vector3(14,-.38f,-1),new Vector3(.12f,.22f,-1),.85f,.19f,authored);
                    Study(3,"sprinkler",fitting,fitting.bounds.center,new Vector3(.38f,.41f,-1),.60f,.29f,authored);
                }
                finally { Shader.SetGlobalVector(Surface,authored); }
            }
            catch(Exception ex) { success=false; Debug.LogException(ex); }
            finally
            {
                if(sprinkler)Destroy(sprinkler.gameObject);
                RenderTexture.active=active;
                if(target)RenderTexture.ReleaseTemporary(target);
                if(reader)Destroy(reader);
                game.SelectSceneLook(originalLook,false);
                HarborLighting.Apply(wasStylized);
                Shader.SetGlobalFloat(WaterTime,water);
                Shader.SetGlobalFloat(LeafTime,leaf);
                game.Warp(playerPosition);
                pose.SetPositionAndRotation(originalPosition,originalRotation);
                eye.orthographicSize=zoom;
                game.enabled=true;
                File.WriteAllText(Path.Combine(folder,"coast-surface.csv"),rows.ToString());
            }
            Debug.Log($"HARBOR_COAST_SURFACE_{(success?"PASS":"FAIL")} {folder}");
            Application.Quit(success?0:2);
        }

        Color32[] Capture()
        {
            var request=new UniversalRenderPipeline.SingleCameraRequest {destination=target};
            if(!RenderPipeline.SupportsRenderRequest(eye,request))throw new InvalidOperationException("No URP camera readback");
            RenderPipeline.SubmitRenderRequest(eye,request);
            RenderTexture.active=target;
            reader.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
            return reader.GetPixels32();
        }

        void Study(int part,string name,Renderer subject,Vector3 sample,Vector3 towardsCamera,float zoom,float radius,Vector4 authored)
        {
            var direction=towardsCamera.normalized;
            eye.transform.SetPositionAndRotation(sample+direction*3.5f,Quaternion.LookRotation(-direction));
            eye.orthographicSize=zoom;
            // The sample is on the optical axis and the camera is orthographic.
            int half=Mathf.Max(2,Mathf.RoundToInt(radius*target.height/(2*zoom)));
            var reference=Capture();
            if(HarborGame.Flag("-harbor-coast-images"))
                File.WriteAllBytes(Path.Combine(folder,name+"-on.jpg"),reader.EncodeToJPG(86));
            Color32[] hidden;
            bool oldHidden=subject.forceRenderingOff;
            try {subject.forceRenderingOff=true; hidden=Capture();}
            finally {subject.forceRenderingOff=oldHidden;}
            var indices=new System.Collections.Generic.List<int>();
            for(int y=target.height/2-half;y<=target.height/2+half;y++)
                for(int x=target.width/2-half;x<=target.width/2+half;x++)
                {
                    int index=y*target.width+x;
                    if(Delta(reference[index],hidden[index])>=12) indices.Add(index);
                }
            if(indices.Count<48)throw new InvalidOperationException($"Sample not visible: {name}, {indices.Count} pixels");
            var retained=new int[256];
            foreach(int i in indices) retained[Luma(reference[i])]++;
            for(int channel=0;channel<Channels.Length;channel++)
            {
                var setting=authored;
                setting[channel]=0;
                Shader.SetGlobalVector(Surface,setting);
                var off=Capture();
                if(channel==part && HarborGame.Flag("-harbor-coast-images"))
                    File.WriteAllBytes(Path.Combine(folder,name+"-off.jpg"),reader.EncodeToJPG(86));
                Shader.SetGlobalVector(Surface,authored);
                var restored=Capture();
                int max=0,changed=0,restoreError=0; long total=0;
                var histogram=new int[256];
                foreach(int i in indices)
                {
                    Color32 a=reference[i],b=off[i];
                    int diff=Delta(a,b);
                    max=Math.Max(max,diff);
                    if(diff>=4)changed++;
                    total+=Math.Abs(a.r-b.r)+Math.Abs(a.g-b.g)+Math.Abs(a.b-b.b);
                    histogram[Luma(b)]++;
                }
                for(int i=0;i<reference.Length;i++)restoreError=Math.Max(restoreError,Delta(reference[i],restored[i]));
                // Cloud attenuation also affects sky-lit characters, metal and river. Its cross-effects
                // are recorded but not classified as leakage; the remaining three channels are local.
                bool effect=channel==part ? changed>=Math.Max(4,indices.Count/100) : channel==0 || max<=1;
                bool pass=restoreError<=1 && effect;
                success &= pass;
                double mean=total/(3.0*indices.Count);
                rows.AppendLine(FormattableString.Invariant($"{name},{Channels[channel]},{Time.frameCount},{indices.Count},{max},{changed},{mean:F3},{Quantile(retained,indices.Count,.1)},{Quantile(retained,indices.Count,.9)},{Quantile(histogram,indices.Count,.1)},{Quantile(histogram,indices.Count,.9)},{restoreError},{pass}"));
                if(!pass)Debug.LogError($"Coast {name}/{Channels[channel]} changed={changed}/{indices.Count} max={max} restore={restoreError}");
            }
        }

        static int Delta(Color32 a,Color32 b)=>Math.Max(Math.Abs(a.r-b.r),Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));
        static int Luma(Color32 c)=>(54*c.r+183*c.g+19*c.b+128)>>8;
        static int Quantile(int[] histogram,int count,double fraction)
        {
            int rank=(int)Math.Ceiling(count*fraction);
            for(int i=0;i<histogram.Length;i++) {rank-=histogram[i]; if(rank<=0)return i;}
            return 255;
        }
    }
}
