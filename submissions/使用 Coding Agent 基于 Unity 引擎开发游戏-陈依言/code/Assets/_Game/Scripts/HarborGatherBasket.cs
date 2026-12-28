using System.Collections.Generic;
using UnityEngine;

namespace SproutHarbor
{
    // Render the same committed batch from the moving orchard into the farmer's hands.
    internal sealed class HarborGatherBasket
    {
        sealed class Fruit
        {
            public readonly Transform node;
            public readonly MeshRenderer renderer;
            public readonly Vector3 meshOrigin;
            public readonly float diameter;
            public Vector3 start, outward;
            public float scaleOnTree, scaleInBasket, arrival;
            public Quaternion rotation;

            public Fruit(Transform node)
            {
                this.node=node;
                renderer=node.GetComponentInChildren<MeshRenderer>();
                meshOrigin=node.InverseTransformPoint(renderer.bounds.center);
                var size=renderer.bounds.size;
                diameter=Mathf.Max(size.x,size.y,size.z);
                node.gameObject.SetActive(false);
            }

            public void Pose(Vector3 center, Quaternion orientation, float scale)
            {
                node.localScale=Vector3.one*scale;
                node.SetPositionAndRotation(center-orientation*(meshOrigin*scale),orientation);
            }
        }

        readonly HarborWorld world;
        readonly Transform basket;
        readonly Dictionary<string,Fruit[]> models=new();
        Fruit[] pieces;
        float releasedAt;
        internal int Count { get; private set; }
        internal int Landed { get; private set; }
        internal float DepartureGap { get; private set; }
        internal bool Visible => basket.gameObject.activeSelf;
        internal Vector3 FruitCenter(int index) => pieces[index].renderer.bounds.center;

        public HarborGatherBasket(HarborWorld world)
        {
            this.world=world;
            basket=world.Model("GatherBasket",Vector3.zero);
            basket.gameObject.SetActive(false);
        }

        public void Open(string model)
        {
            pieces=null;
            if (!string.IsNullOrEmpty(model) && !models.TryGetValue(model,out pieces))
            {
                pieces=new Fruit[world.Orchard.FruitSlots];
                for (int i=0;i<pieces.Length;i++) pieces[i]=new Fruit(world.Model(model,Vector3.zero));
                models.Add(model,pieces);
            }
            Count=0;Landed=0;DepartureGap=0;
        }

        public void Hold(Vector3 left, Vector3 right)
        {
            Vector3 across=right-left;
            var heading=Vector3.Cross(across,Vector3.up);
            var rotation=Quaternion.LookRotation(heading,Vector3.up);
            // The two grips sit 0.70 m apart and toward the back of the basket rim.
            basket.localScale=new Vector3(across.magnitude/.70f,1,1);
            basket.SetPositionAndRotation((left+right)*.5f-rotation*new Vector3(0,.225f,-.052f),rotation);
            basket.gameObject.SetActive(true);
        }

        public void Release(string treeId, int remaining, int taken, float progress)
        {
            if (pieces == null) return;
            releasedAt=progress;
            Count=taken;
            var trunk=world.FruitTreeTransform(treeId);
            for (int i=0;i<Count;i++)
            {
                var fruit=pieces[i];
                int slot=remaining+i;
                var pose=world.Orchard.FruitDeparture(treeId,slot);
                fruit.start=pose.center;
                var arm=pose.center-trunk.position;
                fruit.outward=new Vector3(arm.x,0,arm.z).normalized;
                fruit.scaleOnTree=pose.diameter/fruit.diameter;
                fruit.scaleInBasket=Mathf.Min(pose.diameter,.236f)/fruit.diameter;
                fruit.arrival=.66f+i*.073f;
                fruit.rotation=trunk.rotation;
                fruit.Pose(fruit.start,fruit.rotation,fruit.scaleOnTree);
                fruit.node.gameObject.SetActive(true);
                var actual=fruit.renderer.bounds.center;
                DepartureGap=Mathf.Max(DepartureGap,Vector3.Distance(actual, fruit.start));
            }
        }

        public float Impact(float progress)
        {
            float impact=0;
            for (int i=0;i<Count;i++)
            {
                float since=progress-pieces[i].arrival;
                if (since>=0 && since<.09f) impact+=Mathf.Sin(since*Mathf.PI/.09f)*.60f;
            }
            return Mathf.Clamp01(impact);
        }

        public void Tick(float progress)
        {
            Landed=0;
            for (int i=0;i<Count;i++)
            {
                var fruit=pieces[i];
                float t=Mathf.InverseLerp(releasedAt,fruit.arrival,progress);
                float toward=Mathf.SmoothStep(0f,1f,t);
                float arc=Mathf.Sin(t*Mathf.PI);
                // Two fruit nest in the wider front of the basket. The third rests behind them.
                float across=Count==1 || i==2 ? 0 : (i==0 ? -.112f : .112f);
                float depth=Count==1 ? 0f : (i==2 ? -.072f : .037f);
                var inside=new Vector3(across,i==2 ? .221f : .174f,depth);
                var target=basket.TransformPoint(inside);
                var center=Vector3.Lerp(fruit.start,target,toward) + fruit.outward*(.16f*arc) + Vector3.up*(.17f*arc);
                var tilt=Quaternion.AngleAxis((i==1 ? -1 : 1)*76f*toward,basket.right)*fruit.rotation;
                float scale=Mathf.Lerp(fruit.scaleOnTree,fruit.scaleInBasket,Mathf.SmoothStep(0f,1f,t));
                fruit.Pose(center,tilt,scale);
                if (t>=1f) Landed++;
            }
        }

        public void Close()
        {
            for (int i=0;i<Count;i++) pieces[i].node.gameObject.SetActive(false);
            basket.gameObject.SetActive(false);
            Count=0;Landed=0;
        }
    }
}
