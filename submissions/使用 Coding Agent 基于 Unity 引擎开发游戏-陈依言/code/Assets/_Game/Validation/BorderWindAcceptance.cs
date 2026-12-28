using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const float BorderPhaseA=.65f, BorderPhaseB=2.18f;
        const string BorderKeyword="HARBOR_BORDER_WIND";

        sealed class BorderGroup
        {
            readonly List<(MeshRenderer mesh,Material rest,Material fixedPose)> pieces=new();
            readonly Dictionary<Material,Material> fixedMaterials=new();
            public MeshRenderer example;
            public int Count=>pieces.Count;

            public BorderGroup(Transform scene,string model,Vector3 focus)
            {
                float closest=float.PositiveInfinity;
                foreach(Transform root in scene)
                {
                    if(root.name!=model)continue;
                    foreach(var renderer in root.GetComponentsInChildren<MeshRenderer>())
                    {
                        var paint=renderer.sharedMaterial;
                        var mesh=renderer.GetComponent<MeshFilter>().sharedMesh;
                        Need(paint && paint.IsKeywordEnabled(BorderKeyword) &&
                             mesh.HasVertexAttribute(VertexAttribute.TexCoord0) &&
                             mesh.GetVertexAttributeDimension(VertexAttribute.TexCoord0)>=2,
                            model+" is missing its wind material or bend coordinates");
                        if(!fixedMaterials.TryGetValue(paint,out var copy))
                        {
                            copy=new Material(paint);
                            copy.DisableKeyword(BorderKeyword);
                            fixedMaterials.Add(paint,copy);
                        }
                        pieces.Add((renderer,paint,copy));
                        float distance=(renderer.bounds.center-focus).sqrMagnitude;
                        if(distance<closest) { closest=distance;example=renderer; }
                    }
                }
                Need(example && Count>0,"no live "+model+" at the farm border");
            }

            public void MoveInWind(bool moving)
            {
                foreach(var part in pieces)part.mesh.sharedMaterial=moving?part.rest:part.fixedPose;
            }

            public void Restore()
            {
                MoveInWind(true);
                foreach(var material in fixedMaterials.Values)UnityEngine.Object.Destroy(material);
            }
        }

        static int BorderChanged(Color32[] a,Color32[] b,int threshold)
        {
            int count=0;
            for(int i=0;i<a.Length;i++)
                if(Math.Abs(a[i].r-b[i].r)>=threshold || Math.Abs(a[i].g-b[i].g)>=threshold ||
                   Math.Abs(a[i].b-b[i].b)>=threshold || Math.Abs(a[i].a-b[i].a)>=threshold)count++;
            return count;
        }

        struct RootBand
        {
            public int area,flex,shift,rows;
        }

        // Measure the occupied outline rather than colour inside it; shadows and leaf
        // highlights can vary even when the underlying stem stays in the same place.
        static RootBand BorderRoots(Color32[] still,Color32[] wind,Color32[] shift,int width,int groundRow)
        {
            bool Ink(Color32 p)=>p.r>24 || p.g>24 || p.b>24;
            int height=still.Length/width, first=height, last=0;
            for(int y=Mathf.Clamp(groundRow,0,height-1);y<height;y++)
                for(int i=y*width,end=i+width;i<end;i++)
                    if(Ink(still[i])) { first=Mathf.Min(first,y);last=y;break; }
            Need(last-first>40,"isolated border foliage has no usable silhouette above the ground");
            int rows=Mathf.Clamp(Mathf.RoundToInt((last-first)*.018f),4,14);
            var band=new RootBand{rows=rows};
            for(int i=first*width;i<(first+rows)*width;i++)
            {
                bool reference=Ink(still[i]);
                if(reference)band.area++;
                if(reference!=Ink(wind[i]))band.flex++;
                if(reference!=Ink(shift[i]))band.shift++;
            }
            return band;
        }

        void CheckBorderWind()
        {
            var eye=game.World.View;
            Need(Screen.width==1600 && Screen.height==900,"border wind study requires a 1600x900 player");
            int strength=Shader.PropertyToID("_HarborBorderWind"),seconds=Shader.PropertyToID("_HarborBorderSeconds");
            int crown=Shader.PropertyToID("_HarborCrownClock"),water=Shader.PropertyToID("_HarborStudyClock");
            float savedStrength=Shader.GetGlobalFloat(strength),savedSeconds=Shader.GetGlobalFloat(seconds);
            float oldCrown=Shader.GetGlobalFloat(crown),oldWater=Shader.GetGlobalFloat(water);
            var pose=eye.transform;var oldPos=pose.position;var oldRotation=pose.rotation;
            float oldZoom=eye.orthographicSize;
            int oldMask=eye.cullingMask;var oldClear=eye.clearFlags;var background=eye.backgroundColor;
            string oldLook=HarborSceneLooks.Current.id;bool styled=HarborLighting.Stylized;
            var target=RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var reader=new Texture2D(target.width,target.height,TextureFormat.RGBA32,false,false);
            var request=new UniversalRenderPipeline.SingleCameraRequest{destination=target};
            var baseline=new Color32[target.width*target.height];
            var phaseA=new Color32[baseline.Length];var phaseB=new Color32[baseline.Length];
            BorderGroup shrubs=null,flowers=null;
            void Read(float amount,float time,Color32[] pixels,string picture=null)
            {
                Shader.SetGlobalFloat(strength,amount);Shader.SetGlobalFloat(seconds,time);
                RenderPipeline.SubmitRenderRequest(eye,request);
                var active=RenderTexture.active;
                try
                {
                    RenderTexture.active=target;
                    reader.ReadPixels(new Rect(0,0,target.width,target.height),0,0,false);
                    reader.GetRawTextureData<Color32>().CopyTo(pixels);
                    if(picture!=null && CaptureRequested(picture))
                    {
                        Directory.CreateDirectory(shots);
                        File.WriteAllBytes(Path.Combine(shots,picture+".jpg"),reader.EncodeToJPG(93));
                        Debug.Log($"SPROUT_STILL {picture} size={target.width}x{target.height} frame={Time.frameCount}");
                    }
                }
                finally { RenderTexture.active=active; }
            }

            int GustDifference(int threshold)
            {
                Read(1,BorderPhaseA,phaseA);Read(1,BorderPhaseB,phaseB);
                return BorderChanged(phaseA,phaseB,threshold);
            }

            RootBand IsolatedRoots(MeshRenderer sample,string label)
            {
                var t=sample.transform;var previousPosition=t.position;
                int layer=sample.gameObject.layer;
                var bounds=sample.bounds;
                try
                {
                    sample.gameObject.layer=WindLayer;
                    eye.cullingMask=1<<WindLayer;
                    eye.clearFlags=CameraClearFlags.SolidColor;eye.backgroundColor=Color.black;
                    pose.SetPositionAndRotation(bounds.center+Vector3.back*8f,Quaternion.identity);
                    eye.orthographicSize=Mathf.Max(.23f,bounds.extents.y*1.35f,bounds.extents.x/eye.aspect*1.22f);
                    int groundRow=Mathf.CeilToInt(eye.WorldToScreenPoint(new Vector3(bounds.center.x,.002f,bounds.center.z)).y);
                    Read(0,BorderPhaseA,baseline);Read(1,BorderPhaseB,phaseB);
                    t.position=previousPosition+pose.right*.07f;
                    Read(0,BorderPhaseA,phaseA);
                    var band=BorderRoots(baseline,phaseB,phaseA,target.width,groundRow);
                    Need(band.area>=12 && band.shift>=Math.Max(8,band.area/8) && band.flex<=Math.Max(2,band.area/100),
                        $"{label} root outline: occupied={band.area} windChanged={band.flex} rigidShiftChanged={band.shift} rows={band.rows}");
                    return band;
                }
                finally
                {
                    t.position=previousPosition;
                    sample.gameObject.layer=layer;
                    eye.cullingMask=oldMask;eye.clearFlags=oldClear;eye.backgroundColor=background;
                }
            }

            try
            {
                Need(RenderPipeline.SupportsRenderRequest(eye,request),"URP cannot read the border wind camera");
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("wuthering");
                Shader.SetGlobalFloat(crown,2.25f);Shader.SetGlobalFloat(water,2.25f);
                var focus=new Vector3(.72f,.55f,5.66f);
                var offset=new Vector3(.32f,.90f,-1f).normalized;
                pose.SetPositionAndRotation(focus+offset*6.5f,Quaternion.LookRotation(-offset));
                eye.orthographicSize=1.42f;
                shrubs=new BorderGroup(game.transform,"Shrub",focus);
                flowers=new BorderGroup(game.transform,"Flowers",focus);
                int frame=Time.frameCount;
                Read(0,BorderPhaseA,baseline,"75-BorderStill");
                Read(0,BorderPhaseB,phaseB);
                int still=BorderChanged(baseline,phaseB,1);
                Read(1,BorderPhaseA,phaseA);Read(1,BorderPhaseB,phaseB,"76-BorderWind");
                int fromStill=BorderChanged(baseline,phaseB,6), moving=BorderChanged(phaseA,phaseB,6);
                Read(1,BorderPhaseA,phaseB);
                int restore=BorderChanged(phaseA,phaseB,1);
                // Disable only one family at a time, leaving the production depth, light
                // and shadows in place. Both disabled is the independent scene control.
                shrubs.MoveInWind(false);
                int flowersOnly=GustDifference(6);
                flowers.MoveInWind(false);
                int unrelated=GustDifference(1);
                shrubs.MoveInWind(true);
                int shrubsOnly=GustDifference(6);
                flowers.MoveInWind(true);
                Need(still==0 && restore==0 && unrelated==0 && fromStill>=80 && moving>=80 && shrubsOnly>=30 && flowersOnly>=30,
                    $"border pixels off={still} restored={restore} unrelated={unrelated} on={fromStill} phases={moving} shrub={shrubsOnly} flowers={flowersOnly}");
                var shrubBase=IsolatedRoots(shrubs.example,"shrub");
                var flowerBase=IsolatedRoots(flowers.example,"flowers");
                Need(frame==Time.frameCount,"border wind samples crossed a simulation frame");
                Debug.Log(FormattableString.Invariant($"SPROUT_BORDER_WIND offDelta={still} activeDelta={fromStill} phaseDelta={moving} shrubPixels={shrubsOnly} flowerPixels={flowersOnly} unrelated={unrelated} restore={restore} shrubRootArea={shrubBase.area} shrubRootDrift={shrubBase.flex} shrubShift={shrubBase.shift} flowerRootArea={flowerBase.area} flowerRootDrift={flowerBase.flex} flowerShift={flowerBase.shift} rootRows={shrubBase.rows},{flowerBase.rows} phases={BorderPhaseA:F2},{BorderPhaseB:F2} screen={target.width}x{target.height}"));
            }
            finally
            {
                shrubs?.Restore();flowers?.Restore();
                HarborSceneLooks.Apply(oldLook);HarborLighting.Apply(styled);
                Shader.SetGlobalFloat(strength,savedStrength);Shader.SetGlobalFloat(seconds,savedSeconds);
                Shader.SetGlobalFloat(crown,oldCrown);Shader.SetGlobalFloat(water,oldWater);
                eye.cullingMask=oldMask;eye.clearFlags=oldClear;eye.backgroundColor=background;
                pose.SetPositionAndRotation(oldPos,oldRotation);eye.orthographicSize=oldZoom;
                Destroy(reader);RenderTexture.ReleaseTemporary(target);
            }
        }
    }
}
