using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace SproutHarbor
{
    internal sealed class FieldSprinklerView : MonoBehaviour
    {
        const int Cells = FarmState.Side * FarmState.Side;
        const float SprayDuration = 2.8f;
        static readonly int StartTime = Shader.PropertyToID("_Started");
        readonly Transform[] installed = new Transform[Cells];
        readonly List<Vector3> vertices = new();
        readonly List<int> indices = new();
        readonly List<Color32> colors = new();
        readonly List<Vector2> corners = new();
        readonly List<Vector4> jets = new();
        HarborWorld world;
        Transform ghost;
        Mesh outline, wateringOutline, spray;
        MeshRenderer outlineRenderer, wateringRenderer, sprayRenderer;
        Material water;
        int previewCell = -1;
        bool previewValid;
        int wateringAnchor=-1, wateringStep=-1;
        float stopTime;

        internal int PreviewMask { get; private set; }
        internal int WateringPreviewMask { get; private set; }
        internal bool Spraying => sprayRenderer && sprayRenderer.enabled && gameObject.activeInHierarchy;
        internal bool InstalledVisible(int cell) =>
            (uint)cell < Cells && installed[cell] && installed[cell].gameObject.activeInHierarchy;

        internal static FieldSprinklerView Create(HarborWorld world, Transform root)
        {
            var node = new GameObject("Field irrigation");
            node.transform.SetParent(root,false);
            var view = node.AddComponent<FieldSprinklerView>();
            view.world = world;
            view.enabled = false;
            return view;
        }

        internal void Refresh(FarmState state)
        {
            for (int cell=0; cell<Cells; cell++)
            {
                bool placed=state.HasSprinkler(cell);
                if (placed == InstalledVisible(cell)) continue;
                if (Spraying) StopSpray();
                if (!installed[cell])
                    installed[cell]=world.Model("FieldSprinkler",HarborWorld.Center(cell)+Vector3.up*.095f,parent:transform);
                installed[cell].gameObject.SetActive(placed);
            }
        }

        MeshRenderer Overlay(string label, Mesh mesh, Material material)
        {
            var node=new GameObject(label,typeof(MeshFilter),typeof(MeshRenderer));
            node.transform.SetParent(transform,false);
            node.GetComponent<MeshFilter>().sharedMesh=mesh;
            var renderer=node.GetComponent<MeshRenderer>();
            renderer.sharedMaterial=material;
            renderer.shadowCastingMode=ShadowCastingMode.Off;
            renderer.receiveShadows=false;
            renderer.lightProbeUsage=LightProbeUsage.Off;
            renderer.reflectionProbeUsage=ReflectionProbeUsage.Off;
            renderer.enabled=false;
            return renderer;
        }

        internal void Preview(int cell, bool valid)
        {
            if ((uint)cell>=Cells) cell=-1;
            if (previewCell==cell && previewValid==valid) return;
            previewCell=cell;
            previewValid=valid;
            PreviewMask=0;
            if (ghost) ghost.gameObject.SetActive(false);
            if (outlineRenderer) outlineRenderer.enabled=false;
            if (cell<0) return;

            if (!outline)
            {
                outline=new Mesh {name="Irrigation coverage corners"};
                outline.MarkDynamic();
                outlineRenderer=Overlay("Coverage preview",outline,world.Tint("ffffff"));
            }
            if (valid)
            {
                if (!ghost) ghost=world.Model("FieldSprinkler",Vector3.zero,parent:transform);
                ghost.position=HarborWorld.Center(cell)+Vector3.up*.095f;
                ghost.gameObject.SetActive(true);
                PreviewMask=FarmState.SprinklerFootprint(cell);
            }

            vertices.Clear(); indices.Clear(); colors.Clear();
            FrameCell(cell,valid ? new Color32(255,213,118,255) : new Color32(220,97,68,255));
            for (int i=0;i<Cells;i++)
                if ((PreviewMask & (1<<i))!=0) FrameCell(i,new Color32(118,227,242,255));
            UpdateOutline(outline);
            outlineRenderer.enabled=true;
        }

        internal void PreviewWatering(int anchor,int mask,float charge01)
        {
            if(mask==0)
            {
                if(WateringPreviewMask==0)return;
                wateringRenderer.enabled=false;
                WateringPreviewMask=0;
                return;
            }
            const int steps=12;
            int step=Mathf.FloorToInt(Mathf.Clamp01(charge01)*steps);
            if(mask==WateringPreviewMask && anchor==wateringAnchor && step==wateringStep)return;
            WateringPreviewMask=mask;
            wateringAnchor=anchor;
            wateringStep=step;
            if(!wateringOutline)
            {
                wateringOutline=new Mesh {name="Watering can coverage"};
                wateringOutline.MarkDynamic();
                wateringRenderer=Overlay("Watering charge corners",wateringOutline,world.Tint("ffffff"));
            }
            vertices.Clear(); indices.Clear(); colors.Clear();
            float length=Mathf.Lerp(.145f,.32f,step/(float)steps);
            for(int cell=0;cell<Cells;cell++)
            {
                if((mask & (1<<cell))==0)continue;
                var tint=cell==anchor ? new Color32(255,222,143,255) : new Color32(153,231,246,255);
                FrameCell(cell,new Color32(63,79,99,255),.5f,.084f,length+.025f,.119f);
                FrameCell(cell,tint,.485f,.054f,length,.122f);
            }
            UpdateOutline(wateringOutline);
            wateringRenderer.enabled=true;
        }

        void UpdateOutline(Mesh mesh)
        {
            mesh.Clear();
            mesh.SetVertices(vertices); mesh.SetColors(colors); mesh.SetTriangles(indices,0);
            mesh.RecalculateNormals();
        }

        void FrameCell(int cell,Color32 tint,float extent=.47f,float width=.043f,float length=.23f,float height=.116f)
        {
            Vector3 middle=HarborWorld.Center(cell)+Vector3.up*height;
            for (int corner=0;corner<4;corner++)
            {
                int x=(corner&1)==0 ? -1 : 1;
                int z=(corner&2)==0 ? -1 : 1;
                Vector3 start=middle+new Vector3(x*extent,0,z*extent);
                Bar(start,start+new Vector3(-x*length,0,-z*width),tint);
                Bar(start+new Vector3(0,0,-z*width),start+new Vector3(-x*width,0,-z*length),tint);
            }
        }

        void Bar(Vector3 a,Vector3 b,Color32 tint)
        {
            int first=vertices.Count;
            float left=Mathf.Min(a.x,b.x),right=Mathf.Max(a.x,b.x);
            float top=Mathf.Min(a.z,b.z),bottom=Mathf.Max(a.z,b.z);
            vertices.Add(new(left,a.y,top)); vertices.Add(new(left,a.y,bottom));
            vertices.Add(new(right,a.y,bottom)); vertices.Add(new(right,a.y,top));
            for(int i=0;i<4;i++)colors.Add(tint);
            Quad(first);
        }

        void Quad(int first)
        {
            indices.Add(first); indices.Add(first+1); indices.Add(first+2);
            indices.Add(first); indices.Add(first+2); indices.Add(first+3);
        }

        internal void PlayAtDawn(FarmState state)
        {
            StopSpray();
            if (state.IsRainy) return;
            vertices.Clear(); indices.Clear(); corners.Clear(); jets.Clear();
            for(int origin=0;origin<Cells;origin++)
            {
                if(!state.HasSprinkler(origin)) continue;
                int mask=FarmState.SprinklerFootprint(origin);
                for(int target=0;target<Cells;target++)
                    if((mask & (1<<target))!=0 && state.plots[target].tilled)
                        AddJet(origin,target);
            }
            if(vertices.Count==0) return;
            if(!spray)
            {
                var shader=Resources.Load<Shader>("HarborArt/SprinklerDrops");
                if(!shader) throw new System.InvalidOperationException("Missing sprinkler drop shader");
                water=new Material(shader){name="Morning sprinkler water"};
                spray=new Mesh{name="Morning water arcs"};
                spray.MarkDynamic();
                sprayRenderer=Overlay("Morning spray",spray,water);
            }
            spray.Clear();
            spray.SetVertices(vertices); spray.SetUVs(0,corners); spray.SetUVs(1,jets); spray.SetTriangles(indices,0);
            spray.bounds=new Bounds(Vector3.up*.7f,new Vector3(FarmState.Side*HarborWorld.Spacing+1,2.6f,FarmState.Side*HarborWorld.Spacing+1));
            water.SetFloat(StartTime,Time.timeSinceLevelLoad);
            stopTime=Time.timeSinceLevelLoad+SprayDuration;
            sprayRenderer.enabled=true;
            enabled=true;
        }

        void AddJet(int origin,int target)
        {
            var center=HarborWorld.Center(origin);
            var direction=(HarborWorld.Center(target)-center).normalized;
            for(int bead=0;bead<10;bead++)
            {
                int first=vertices.Count;
                var seed=new Vector4(direction.x,direction.z,Mathf.Repeat(bead*.1f+target*.173f,1),bead%3);
                for(int j=0;j<4;j++)
                {
                    vertices.Add(center); jets.Add(seed);
                    corners.Add(new Vector2(j==1 || j==2 ? 1 : -1,j>=2 ? 1 : -1));
                }
                Quad(first);
            }
        }

        void Update()
        {
            if(Time.timeSinceLevelLoad>=stopTime) StopSpray();
        }
        internal void StopSpray()
        {
            if(sprayRenderer) sprayRenderer.enabled=false;
            enabled=false;
        }
        void OnDestroy()
        {
            if(outline) Destroy(outline);
            if(wateringOutline) Destroy(wateringOutline);
            if(spray) Destroy(spray);
            if(water) Destroy(water);
        }
    }
}
