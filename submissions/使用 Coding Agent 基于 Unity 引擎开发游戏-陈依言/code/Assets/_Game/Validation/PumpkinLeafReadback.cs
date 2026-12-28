using System;
using System.IO;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal static class PumpkinLeafReadback
    {
        // Read the real player's render target. Only the crop's projected rectangle goes back to the CPU.
        static RectInt CropBounds(Camera eye, Bounds bounds)
        {
            Vector2 low = Vector2.positiveInfinity, high = Vector2.negativeInfinity;
            for (int i=0; i<8; i++)
            {
                Vector3 sign = new Vector3((i&1)==0?-1:1,(i&2)==0?-1:1,(i&4)==0?-1:1);
                Vector2 point = eye.WorldToScreenPoint(bounds.center+Vector3.Scale(bounds.extents,sign));
                low = Vector2.Min(low,point);
                high = Vector2.Max(high,point);
            }
            int x = Mathf.Clamp(Mathf.FloorToInt(low.x)-5,0,Screen.width-1);
            int y = Mathf.Clamp(Mathf.FloorToInt(low.y)-5,0,Screen.height-1);
            return new RectInt(x,y,Mathf.Clamp(Mathf.CeilToInt(high.x)+5,x+1,Screen.width)-x,
                               Mathf.Clamp(Mathf.CeilToInt(high.y)+5,y+1,Screen.height)-y);
        }

        internal static void Check(HarborGame game, MeshRenderer subject, string folder)
        {
            var eye = game.World.View;
            var sun = RenderSettings.sun;
            var source = subject.sharedMaterial;
            if (!source.IsKeywordEnabled("HARBOR_THIN_LEAF"))
                throw new InvalidOperationException("The pumpkin did not receive its thin-leaf material.");
            string look = HarborSceneLooks.Current.id;
            bool stylized = HarborLighting.Stylized;
            var rotation = sun.transform.rotation;
            var shadows = sun.shadows;
            var casting = subject.shadowCastingMode;
            var solarVector = Shader.GetGlobalVector("_HarborLookSunDirection");
            int property = Shader.PropertyToID("_LeafTransmission");
            var isolated = new Material(source);
            var amount = isolated.GetFloat(property);
            var rect = CropBounds(eye,subject.bounds);
            var target = RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var previous = RenderTexture.active;
            var reader = new Texture2D(rect.width,rect.height,TextureFormat.RGBA32,false,false);
            try
            {
                subject.sharedMaterial = isolated;
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("wuthering");
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                Color32[] Read(string save = null)
                {
                    RenderPipeline.SubmitRenderRequest(eye,request);
                    RenderTexture.active = target;
                    reader.ReadPixels(new Rect(rect.x,rect.y,rect.width,rect.height),0,0,false);
                    if (save!=null)
                        File.WriteAllBytes(Path.Combine(folder,save+".jpg"),reader.EncodeToJPG(94));
                    return reader.GetPixels32();
                }

                int Compare(string name, bool save)
                {
                    isolated.SetFloat(property,amount);
                    var on = Read(save?"pumpkin-back-on":null);
                    subject.shadowCastingMode = ShadowCastingMode.ShadowsOnly;
                    var hidden = Read();
                    subject.shadowCastingMode = casting;
                    isolated.SetFloat(property,0);
                    var off = Read(save?"pumpkin-back-off":null);
                    isolated.SetFloat(property,amount);
                    var restored = Read();
                    int greens=0, greensChanged=0, oranges=0, orangesChanged=0, restore=0;
                    for (int i=0; i<off.Length; i++)
                    {
                        if (Diff(on[i],restored[i])>1) restore++;
                        if (Diff(on[i],hidden[i])<12) continue;
                        var c=off[i];
                        bool changed = Diff(c,on[i])>=4;
                        if (c.g>c.r+3 && c.g>c.b+14) { greens++; if (changed) greensChanged++; }
                        if (c.r>c.g+32 && c.g>c.b+23) { oranges++; if (changed) orangesChanged++; }
                    }
                    Debug.Log($"SPROUT_PUMPKIN_LIGHT {name} green={greens} greenChanged={greensChanged} orange={oranges} orangeChanged={orangesChanged} restore={restore}");
                    // Subpixel silhouettes can mix two materials. Use an interior-sized control region.
                    if (greens<40 || oranges<40 || orangesChanged>Math.Max(3,oranges/100) || restore>0)
                        throw new InvalidOperationException("Pumpkin light mask or restore failed: "+name);
                    return greensChanged;
                }

                int coast = Compare("coast",false);
                // An unoccluded grazing sun isolates the directional response of the material.
                sun.shadows = LightShadows.None;
                var toViewer = Vector3.ProjectOnPlane(-eye.transform.forward,Vector3.up).normalized;
                void DirectSun(Vector3 toLight)
                {
                    sun.transform.rotation = Quaternion.LookRotation(-toLight.normalized);
                    Shader.SetGlobalVector("_HarborLookSunDirection",toLight.normalized);
                }
                DirectSun(toViewer+Vector3.up*.18f);
                int front = Compare("front",false);
                DirectSun(-toViewer+Vector3.up*.18f);
                int back = Compare("back",true);
                if (coast<3 || back<30 || back<=front*2)
                    throw new InvalidOperationException($"Pumpkin directional response: coast={coast}, front={front}, back={back}");
            }
            finally
            {
                subject.sharedMaterial = source;
                subject.shadowCastingMode = casting;
                HarborSceneLooks.Apply(look);
                HarborLighting.Apply(stylized);
                sun.transform.rotation=rotation;
                sun.shadows=shadows;
                Shader.SetGlobalVector("_HarborLookSunDirection",solarVector);
                RenderTexture.active=previous;
                RenderTexture.ReleaseTemporary(target);
                UnityEngine.Object.Destroy(reader);
                UnityEngine.Object.Destroy(isolated);
            }
        }

        static int Diff(Color32 a,Color32 b) =>
            Math.Max(Math.Abs(a.r-b.r),Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));
    }
}
