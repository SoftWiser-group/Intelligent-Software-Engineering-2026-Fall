using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    public sealed partial class HarborAcceptance
    {
        const string WindTree="west-path";
        const int WindLayer=30;

        sealed class FruitSilhouette
        {
            readonly bool[] pixels;
            readonly int width;
            public readonly int area;
            public readonly Vector2 center;
            public bool Contains(int index)=>pixels[index];

            public FruitSilhouette(Color32[] isolated,int width)
            {
                pixels=new bool[isolated.Length];
                this.width=width;
                long sx=0,sy=0;int count=0;
                for(int i=0;i<isolated.Length;i++)
                {
                    var c=isolated[i];
                    // The sky in the reference pass is black. This includes the brown stem and green calyx.
                    if(c.r<32 && c.g<32 && c.b<32)continue;
                    pixels[i]=true;count++;sx+=i%width;sy+=i/width;
                }
                Need(count>=80 && count<isolated.Length/5,"single-fruit silhouette missing or exposed background");
                area=count;center=new Vector2(sx/(float)count,sy/(float)count);
            }

            public float AlignedIoU(FruitSilhouette next)
            {
                var shift=Vector2Int.RoundToInt(next.center-center);
                int intersection=0;
                for(int i=0;i<pixels.Length;i++)
                {
                    if(!pixels[i])continue;
                    int x=i%width+shift.x, y=i/width+shift.y;
                    if((uint)x<width && (uint)y<pixels.Length/width && next.pixels[y*width+x])intersection++;
                }
                return intersection/(float)(area+next.area-intersection);
            }
        }

        static void CheckFruitSockets(HarborOrchard orchard,MeshRenderer tree)
        {
            var socket=new List<Vector4>();
            for(int slot=0;slot<orchard.FruitSlots;slot++)
            {
                var mesh=orchard.FruitMesh(slot);
                mesh.GetUVs(2,socket);
                Need(socket.Count==mesh.vertexCount && socket.Count!=0,"fruit slot missing UV3 branch anchors");
                var tags=mesh.colors32;
                Need(tags.Length==socket.Count,"fruit pigment missing");
                var anchor=socket[0];int fruit=0,stemOrCalyx=0;
                for(int i=0;i<socket.Count;i++)
                {
                    Need((socket[i]-anchor).sqrMagnitude<1e-10f && socket[i].w==1f,"fruit skin or stem has a different branch pivot");
                    var c=tags[i];
                    if(c.r>c.g+40)fruit++; else stemOrCalyx++;
                }
                Need(fruit>0 && stemOrCalyx>0,"a painted fruit or its stalk was absent");
                var position=tree.transform.TransformPoint(new Vector3(anchor.x,anchor.y,anchor.z));
                Need(Vector3.Distance(position,orchard.FruitAnchorPosition(WindTree,slot))<.002f,"authored fruit slot anchor drifted");
            }
        }

        static bool MandarinSkin(Color32 c)=>c.r>=90 && c.r-c.g>=28 && 100*c.r>=150*c.g && 100*c.g>=158*c.b;
        static bool WindPixelChanged(Color32 a, Color32 b)=>
            Mathf.Abs(a.r-b.r)>=12 || Mathf.Abs(a.g-b.g)>=12 || Mathf.Abs(a.b-b.b)>=12;

        IEnumerator CheckFruitWind()
        {
            var orchard=game.World.Orchard;
            var tree=orchard.RendererFor(WindTree);
            CheckFruitSockets(orchard,tree);
            var eye=game.World.View;
            var canvas=GameObject.Find("Harbor HUD").GetComponent<Canvas>();
            var oldPosition=eye.transform.position;var oldRotation=eye.transform.rotation;
            float oldSize=eye.orthographicSize,oldRate=Time.timeScale;
            int oldMode=orchard.Mode,oldCount=game.State.Remaining(WindTree);
            int oldMask=eye.cullingMask;var oldClear=eye.clearFlags;var oldBackground=eye.backgroundColor;
            bool oldHud=canvas.enabled,oldGame=game.enabled,oldStyle=HarborLighting.Stylized;
            string oldLook=HarborSceneLooks.Current.id;
            float oldClock=Shader.GetGlobalFloat("_HarborCrownClock"),oldWater=Shader.GetGlobalFloat("_HarborStudyClock");
            var node=new GameObject("Rigid fruit reference"){layer=WindLayer};
            node.transform.SetParent(tree.transform,false);
            node.AddComponent<MeshFilter>().sharedMesh=orchard.FruitMesh(0);
            var solo=node.AddComponent<MeshRenderer>();solo.shadowCastingMode=ShadowCastingMode.Off;solo.enabled=false;
            var target=RenderTexture.GetTemporary(Screen.width,Screen.height,24,RenderTextureFormat.ARGB32,RenderTextureReadWrite.sRGB);
            var reader=new Texture2D(target.width,target.height,TextureFormat.RGBA32,false);
            Color32[] Frame()
            {
                FruitVisibilityStudy.ReadCamera(eye,target,reader);
                return reader.GetPixels32();
            }
            FruitSilhouette Isolate(float clock)
            {
                Shader.SetGlobalFloat("_HarborCrownClock",clock);
                var background=eye.backgroundColor;
                eye.cullingMask=1<<WindLayer;eye.clearFlags=CameraClearFlags.SolidColor;eye.backgroundColor=Color.black;
                solo.sharedMaterial=tree.sharedMaterial;solo.enabled=true;
                try{return new FruitSilhouette(Frame(),target.width);}
                finally{solo.enabled=false;eye.cullingMask=oldMask;eye.clearFlags=oldClear;eye.backgroundColor=background;}
            }
            try
            {
                game.enabled=false;canvas.enabled=false;Time.timeScale=0;
                HarborLighting.Apply(true);HarborSceneLooks.Apply("storybook");
                Shader.SetGlobalFloat("_HarborStudyClock",2.25f);
                orchard.SetMode(2);
                var average=Vector3.zero;
                for(int slot=0;slot<orchard.FruitSlots;slot++)average+=orchard.FruitPosition(WindTree,slot);
                var focus=average/orchard.FruitSlots+Vector3.up*.20f;
                eye.transform.position=focus-eye.transform.forward*14f;
                eye.orthographicSize=1.65f;

                // Select both extrema of slot one's projected motion over the same fixed four-second gust.
                float min=float.MaxValue,max=float.MinValue,a=0f,b=0f;
                for(int step=1;step<=48;step++)
                {
                    float t=step/12f;
                    float x=eye.WorldToScreenPoint(orchard.FruitPosition(WindTree,0,t)).x;
                    if(x<min){min=x;a=t;}
                    if(x>max){max=x;b=t;}
                }
                Need(max-min>=2f,"authored orchard did not predict a visible gust");
                orchard.SetMode(0);
                var stillA=Isolate(a);var stillB=Isolate(b);
                float fixedPixels=(stillB.center-stillA.center).magnitude;
                Need(fixedPixels<.35f,"the baseline fruit moved without crown animation");
                float delta=0f,iou=0f,error=0f;
                FruitSilhouette atB=null;
                for(int mode=1;mode<=2;mode++)
                {
                    orchard.SetMode(mode);
                    var atA=Isolate(a);atB=Isolate(b);
                    Vector2 measured=atB.center-atA.center;
                    Vector2 predicted=eye.WorldToScreenPoint(orchard.FruitPosition(WindTree,0,b))-eye.WorldToScreenPoint(orchard.FruitPosition(WindTree,0,a));
                    delta=measured.magnitude;iou=atA.AlignedIoU(atB);error=(measured-predicted).magnitude;
                    Need(delta>=2f && iou>=.90f && error<=1.1f,
                        $"fruit wind mismatch for mode {mode}, motion {delta:F2}px IoU {iou:F3} prediction error {error:F2}px");
                }

                // Compare the production meshes with two, one and no fruit at exactly the same wind time.
                orchard.SetFruitCount(WindTree,0);var bare=Frame();
                orchard.SetFruitCount(WindTree,2);var two=Frame();
                orchard.SetFruitCount(WindTree,1);var one=Frame();
                int visible=0,changed=0,removed=0;
                for(int i=0;i<one.Length;i++)
                {
                    if(!MandarinSkin(two[i]) || !WindPixelChanged(two[i],bare[i]))continue;
                    if(atB.Contains(i))
                    {
                        visible++;if(WindPixelChanged(one[i],two[i]))changed++;
                    }
                    else if(WindPixelChanged(one[i],two[i]))removed++;
                }
                Need(visible>=80 && removed>=80 && changed<=Mathf.Max(2,visible*.02f),
                    $"fruit-count mesh changed the surviving slot: visible {visible}, changed {changed}, removed {removed}");
                orchard.SetFruitCount(WindTree,3);
                for(int phase=0;phase<2;phase++)
                {
                    string name=phase==0?"60-FruitWindA":"61-FruitWindB";
                    if(!CaptureRequested(name))continue;
                    Shader.SetGlobalFloat("_HarborCrownClock",phase==0?a:b);
                    yield return rendered;
                    WritePlayerPicture(name);
                }
                Debug.Log(FormattableString.Invariant($"SPROUT_FRUIT_WIND slots={orchard.FruitSlots} animatedModes=2 clocks={a:F3},{b:F3} baselinePx={fixedPixels:F3} travelPx={delta:F3} alignedIoU={iou:F3} predictionErrorPx={error:F3} retainedPixels={visible} changedRetained={changed} removedPixels={removed}"));
            }
            finally
            {
                node.SetActive(false);Destroy(node);Destroy(reader);RenderTexture.ReleaseTemporary(target);
                orchard.SetFruitCount(WindTree,oldCount);orchard.SetMode(oldMode);
                Shader.SetGlobalFloat("_HarborCrownClock",oldClock);Shader.SetGlobalFloat("_HarborStudyClock",oldWater);
                eye.cullingMask=oldMask;eye.clearFlags=oldClear;eye.backgroundColor=oldBackground;
                HarborSceneLooks.Apply(oldLook);HarborLighting.Apply(oldStyle);
                eye.transform.SetPositionAndRotation(oldPosition,oldRotation);eye.orthographicSize=oldSize;
                canvas.enabled=oldHud;Time.timeScale=oldRate;game.enabled=oldGame;
            }
        }
    }
}
