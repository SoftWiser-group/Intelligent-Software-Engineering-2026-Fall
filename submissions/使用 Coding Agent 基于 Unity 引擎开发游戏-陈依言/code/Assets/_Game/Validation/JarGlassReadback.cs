using System;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace SproutHarbor
{
    internal static class JarGlassReadback
    {
        internal static void Check(HarborGame game)
        {
            var camera = game.World.View;
            var jar = game.World.Serving.GetComponentInChildren<MeshRenderer>();
            var material = jar.sharedMaterial;
            string previousLook = HarborSceneLooks.Current.id;
            bool stylized = HarborLighting.Stylized;
            int property = Shader.PropertyToID("_HarborFinishCount");
            float authored = material.GetFloat(property);
            if (authored != 1) throw new InvalidOperationException("Expected one painted glass swatch on the serving jar");

            int w = Screen.width, h = Screen.height;
            var target = RenderTexture.GetTemporary(w,h,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var reader = new Texture2D(w,h,TextureFormat.RGBA32,false,false);
            var active = RenderTexture.active;
            try
            {
                HarborLighting.Apply(true);
                HarborSceneLooks.Apply("wuthering");
                var request = new UniversalRenderPipeline.SingleCameraRequest { destination = target };
                Color32[] Read()
                {
                    RenderPipeline.SubmitRenderRequest(camera,request);
                    RenderTexture.active = target;
                    reader.ReadPixels(new Rect(0,0,w,h),0,0,false);
                    return reader.GetPixels32();
                }

                var reference = Read();
                material.SetFloat(property,0);
                var matte = Read();
                material.SetFloat(property,authored);
                var restored = Read();

                Bounds b = jar.bounds;
                Vector2 lo = Vector2.positiveInfinity, hi = Vector2.negativeInfinity;
                for (int corner = 0; corner < 8; corner++)
                {
                    var sign = new Vector3((corner&1)==0 ? -1:1,(corner&2)==0 ? -1:1,(corner&4)==0 ? -1:1);
                    Vector2 uv = camera.WorldToViewportPoint(b.center+Vector3.Scale(sign,b.extents));
                    Vector2 pixel = new Vector2(uv.x*w,uv.y*h);
                    lo = Vector2.Min(lo,pixel); hi = Vector2.Max(hi,pixel);
                }
                int changed = 0, outside = 0, repeat = 0;
                for (int i = 0; i < reference.Length; i++)
                {
                    if (Delta(reference[i],restored[i]) > 1) repeat++;
                    if (Delta(reference[i],matte[i]) < 4) continue;
                    int x = i%w, y = i/w;
                    if (x < lo.x-1 || x > hi.x+1 || y < lo.y-1 || y > hi.y+1) outside++;
                    else changed++;
                }
                if (changed < 8 || outside != 0 || repeat != 0)
                    throw new InvalidOperationException($"Jar glass pixels: changed={changed}, outside={outside}, repeat={repeat}");
                Debug.Log($"SPROUT_JAR_GLASS look=wuthering changed={changed} outside={outside} restore={repeat} screen={w}x{h}");
            }
            finally
            {
                material.SetFloat(property,authored);
                HarborSceneLooks.Apply(previousLook);
                HarborLighting.Apply(stylized);
                RenderTexture.active = active;
                RenderTexture.ReleaseTemporary(target);
                UnityEngine.Object.Destroy(reader);
            }
        }

        static int Delta(Color32 a, Color32 b) =>
            Math.Max(Math.Abs(a.r-b.r), Math.Max(Math.Abs(a.g-b.g),Math.Abs(a.b-b.b)));
    }
}
